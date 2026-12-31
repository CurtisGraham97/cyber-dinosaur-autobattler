# Online play relay

Online games need a small meeting point on the internet, because home routers block
incoming connections. This relay passes messages between the host and up to five guests, and
nothing else:

- The game still runs on the host's PC. The relay can't read or change the messages, which
  are encrypted with the join code, and it never sees the code.
- Nobody opens a port on their router, and no player sees another's address. The relay's
  provider (Cloudflare) does see them all.

It runs on Cloudflare Workers. Their free plan includes 100,000 requests a day. Past that,
connections fail until the next day.

## Setting it up (once)

1. Create a free account at https://dash.cloudflare.com/sign-up.
2. Install Node.js (the LTS version) from https://nodejs.org.
3. Open a terminal in this folder and run:

   ```
   npx wrangler login
   npx wrangler deploy
   ```

   The first command opens your browser to approve access. The second ends by printing an
   address such as `https://cyberdino-relay.yourname.workers.dev`.
4. Put that address in `scripts/net/net_session.gd`, starting with `wss://`:

   ```
   const RELAY := "wss://cyberdino-relay.yourname.workers.dev"
   ```

Everyone who plays needs a copy of the game with this address in it.

Deploy again whenever `worker.js` changes. Addresses start with `/v2/` since the relay has
carried more than one guest: copies of the game from before that can't connect any more, and
newer ones can't connect to an older relay.

## Testing on one PC

Run `npx wrangler dev --port 8799` here, then start two copies of the game with
`-- --relay=ws://127.0.0.1:8799`. In the Godot editor, use Debug > Customize Run Instances.
This option only works in debug builds.
