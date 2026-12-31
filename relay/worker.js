// Passes messages between the host of an online game and up to five guests. It can't read them:
// they are encrypted with the join code, which never comes here. See README.md to deploy it.
//
// Players connect to /v2/<room>/host or /v2/<room>/guest, with ?id= to recognise one coming back.
// Each guest has a number, from 1. Binary messages from the host start with a byte for who they
// are for, and those to the host with one for who they are from. Guests never see the numbers.
//
// The relay sends the host "peer 2" once guest 2 is connected and "left 2" when they go, and
// guests "peer" and "left" about the host. The host can send "kick 2" to cut a guest off, and
// "size 3" to let in three guests at most.

import { DurableObject } from "cloudflare:workers";

const MAX_MESSAGE = 65536;
const MAX_GUESTS = 5;
// Messages each player may send: a steady rate per second, and a burst. The host may send as
// many to each guest.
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
    const path = url.pathname.match(/^\/v2\/([0-9a-f]{32})\/(host|guest)$/);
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
    const isHost = url.pathname.endsWith("/host");
    const id = url.searchParams.get("id");
    const [client, server] = Object.values(new WebSocketPair());
    const response = new Response(null, { status: 101, webSocket: client });

    const host = this.find(0);
    let slot = 0;
    let current = host;
    if (isHost) {
      if (host && host.deserializeAttachment().id !== id) {
        return this.refuse(server, response, FULL);
      }
    } else {
      if (!host) {
        return this.refuse(server, response, NO_GAME);
      }
      const size = host.deserializeAttachment().size;
      current = this.guests().find((guest) => guest.deserializeAttachment().id === id);
      slot = current ? current.deserializeAttachment().slot : 1;
      while (!current && this.find(slot)) {
        slot++;
      }
      if (slot > size) {
        return this.refuse(server, response, FULL);
      }
    }
    if (current) {
      this.drop(current, REPLACED);
    }
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ slot, id, size: MAX_GUESTS });
    for (const guest of isHost ? this.guests() : [server]) {
      this.find(0).send(`peer ${guest.deserializeAttachment().slot}`);
      guest.send("peer");
    }
    return response;
  }

  webSocketMessage(socket, message) {
    const player = socket.deserializeAttachment();
    if (player.gone) {
      return;
    }
    const isHost = player.slot === 0;
    const size = typeof message === "string" ? message.length : message.byteLength;
    if (size > MAX_MESSAGE || !this.withinRate(socket, isHost ? MAX_GUESTS : 1)) {
      this.leave(socket, ABUSE);
      return;
    }
    if (typeof message !== "string") {
      const bytes = new Uint8Array(message);
      if (!isHost) {
        const labelled = new Uint8Array(bytes.length + 1);
        labelled[0] = player.slot;
        labelled.set(bytes, 1);
        this.find(0)?.send(labelled);
      } else if (bytes[0] > 0) {
        this.find(bytes[0])?.send(bytes.slice(1));
      }
      return;
    }
    const order = isHost && message.match(/^(kick|size) ([1-9])$/);
    if (!order) {
      return;
    }
    const number = Number(order[2]);
    if (order[1] === "size") {
      socket.serializeAttachment({ ...player, size: Math.min(number, MAX_GUESTS) });
    } else {
      const guest = this.find(number);
      if (guest) {
        this.leave(guest, KICKED);
      }
    }
  }

  webSocketClose(socket) {
    this.leave(socket, 1000);
  }

  webSocketError(socket) {
    this.leave(socket, 1011);
  }

  // Close a player's connection and tell those it was connected to.
  leave(socket, code) {
    const { slot, gone } = socket.deserializeAttachment();
    this.drop(socket, code);
    if (gone) {
      return;
    }
    if (slot > 0) {
      this.find(0)?.send(`left ${slot}`);
    } else {
      this.guests().forEach((guest) => guest.send("left"));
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

  // Everyone here who hasn't gone.
  players() {
    return this.ctx.getWebSockets().filter((socket) => {
      const player = socket.deserializeAttachment();
      return player && !player.gone && socket.readyState === WebSocket.OPEN;
    });
  }

  guests() {
    return this.players().filter((socket) => socket.deserializeAttachment().slot > 0);
  }

  // The host is number 0.
  find(slot) {
    return this.players().find((socket) => socket.deserializeAttachment().slot === slot);
  }

  withinRate(socket, share) {
    const now = Date.now();
    const most = BURST * share;
    const last = this.budgets.get(socket) ?? { left: most, at: now };
    const left = Math.min(last.left + ((now - last.at) / 1000) * RATE * share, most) - 1;
    this.budgets.set(socket, { left, at: now });
    return left >= 0;
  }
}
