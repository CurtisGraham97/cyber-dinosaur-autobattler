// Passes messages between the two players of an online game. It can't read them: they are
// encrypted with the join code, which never comes here. See README.md to deploy it.
//
// Players connect to /<room>/host or /<room>/guest, with ?id= to recognise one coming back.
// The relay sends "peer" to both once both are connected, and "left" when the other goes.
// The host can send "kick" to cut the guest off.

import { DurableObject } from "cloudflare:workers";

const MAX_MESSAGE = 65536;
// Messages each player may send: a steady rate per second, and a burst.
const RATE = 20;
const BURST = 60;

const NO_GAME = 4001;
const FULL = 4002;
const KICKED = 4003;
const REPLACED = 4004;
const ABUSE = 4005;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.match(/^\/([0-9a-f]{32})\/(host|guest)$/);
    if (!path || !/^[0-9a-f]{32}$/.test(url.searchParams.get("id") ?? "")) {
      return new Response("Not found", { status: 404 });
    }
    if (request.headers.get("Upgrade") !== "websocket") {
      return new Response("Expected a WebSocket", { status: 426 });
    }
    const { success } = await env.CONNECTIONS.limit({ key: request.headers.get("CF-Connecting-IP") ?? "" });
    if (!success) {
      return new Response("Too many connections", { status: 429 });
    }
    return env.ROOMS.get(env.ROOMS.idFromName(path[1])).fetch(request);
  },
};

export class Room extends DurableObject {
  budgets = new Map();

  async fetch(request) {
    const url = new URL(request.url);
    const role = url.pathname.split("/")[2];
    const id = url.searchParams.get("id");
    const [client, server] = Object.values(new WebSocketPair());
    const response = new Response(null, { status: 101, webSocket: client });

    const current = this.find(role);
    if (current && current.deserializeAttachment().id !== id) {
      return this.refuse(server, response, FULL);
    }
    if (role === "guest" && !this.find("host")) {
      return this.refuse(server, response, NO_GAME);
    }
    if (current) {
      this.drop(current, REPLACED);
    }
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ role, id });
    const other = this.find(role === "host" ? "guest" : "host");
    if (other) {
      server.send("peer");
      other.send("peer");
    }
    return response;
  }

  webSocketMessage(socket, message) {
    const { role, gone } = socket.deserializeAttachment();
    if (gone) {
      return;
    }
    const size = typeof message === "string" ? message.length : message.byteLength;
    if (size > MAX_MESSAGE || !this.withinRate(socket)) {
      this.leave(socket, ABUSE);
      return;
    }
    const other = this.find(role === "host" ? "guest" : "host");
    if (!other) {
      return;
    }
    if (typeof message !== "string") {
      other.send(message);
    } else if (role === "host" && message === "kick") {
      this.leave(other, KICKED);
    }
  }

  webSocketClose(socket) {
    this.leave(socket, 1000);
  }

  webSocketError(socket) {
    this.leave(socket, 1011);
  }

  // Close a player's connection and tell the other one.
  leave(socket, code) {
    const { role, gone } = socket.deserializeAttachment();
    this.drop(socket, code);
    if (!gone) {
      this.find(role === "host" ? "guest" : "host")?.send("left");
    }
  }

  drop(socket, code) {
    socket.serializeAttachment({ ...socket.deserializeAttachment(), gone: true });
    this.budgets.delete(socket);
    try {
      socket.close(code);
    } catch {
      // Already closed.
    }
  }

  refuse(server, response, code) {
    server.accept();
    server.close(code);
    return response;
  }

  find(role) {
    return this.ctx.getWebSockets().find((socket) => {
      const player = socket.deserializeAttachment();
      return player?.role === role && !player.gone && socket.readyState === WebSocket.OPEN;
    });
  }

  withinRate(socket) {
    const now = Date.now();
    const last = this.budgets.get(socket) ?? { left: BURST, at: now };
    const left = Math.min(last.left + ((now - last.at) / 1000) * RATE, BURST) - 1;
    this.budgets.set(socket, { left, at: now });
    return left >= 0;
  }
}
