/**
 * Node.js client for the local wxkit service.
 *
 * Start the service next to WeChat (`wxkit serve --instance sandbox:agent --port 8790`), then:
 *
 *   import { Wxkit } from 'wxkit-client';
 *   const bot = new Wxkit('http://127.0.0.1:8790');
 *   bot.on('message', async (msg) => {
 *     if (msg.room && msg.mentionSelf) await msg.replyQuote('在呢', msg.talker); // quote + @ back
 *     else if (msg.text === 'ping') await msg.say('pong');
 *   });
 *   await bot.start();
 *
 * HTTP + Server-Sent Events, no runtime dependencies (Node 18+ fetch).
 */
import { EventEmitter } from 'node:events';

export class WxkitError extends Error {
	constructor(message: string, public status = 0, public code?: string) {
		super(message);
		this.name = 'WxkitError';
	}
}

export interface Member {
	id: string;
	name: string;
	groupNick: string;
	remark: string;
	nick: string;
}

type Mention = string | { id: string };
const ids = (mentions: Mention[]) => mentions.map((m) => (typeof m === 'string' ? m : m.id));

export class Contact {
	constructor(readonly bot: Wxkit, readonly id: string, readonly name = '', readonly alias = '') {}
	say(text: string) {
		return this.bot.say(this.id, text);
	}
}

export class Room {
	constructor(readonly bot: Wxkit, readonly id: string, readonly topic = '') {}

	/** Send to the group; mentions are real @s (wxid, name / group nickname / pinyin, or a Member). */
	say(text: string, ...mentions: Mention[]) {
		return this.bot.say(this.id, text, { mentions: ids(mentions) });
	}

	/** All members, or those matching `query` the way WeChat's @ list searches (best first). */
	async members(query?: string): Promise<Member[]> {
		const rows = await this.bot.get(`/rooms/${encodeURIComponent(this.id)}/members`, query ? { q: query } : undefined);
		return rows.map((r: any) => ({ id: r.id, name: r.name, groupNick: r.group_nick ?? '', remark: r.remark ?? '', nick: r.nick ?? '' }));
	}

	async member(query: string): Promise<Member | null> {
		const found = await this.members(query);
		return found.length === 1 ? found[0] : null;
	}
}

export class Message {
	readonly id: string;
	readonly chat: string;
	readonly room: string | null;
	readonly talker: string;
	readonly talkerName: string;
	readonly isSelf: boolean;
	readonly type: string;
	readonly kind: string;
	readonly text: string;
	readonly mentionSelf: boolean;
	readonly quote: string | null;
	readonly quoteTalker: string | null;
	readonly timestamp: number;
	readonly mediaMd5: string | null;

	constructor(readonly bot: Wxkit, data: any) {
		this.id = String(data.id);
		this.chat = data.chat;
		this.room = data.room ?? null;
		this.talker = data.talker;
		this.talkerName = data.talker_name ?? '';
		this.isSelf = Boolean(data.self);
		this.type = data.type;
		this.kind = data.kind;
		this.text = data.text ?? '';
		this.mentionSelf = Boolean(data.mention_self);
		this.quote = data.quote ?? null;
		this.quoteTalker = data.quote_talker ?? null;
		this.timestamp = data.timestamp ?? 0;
		this.mediaMd5 = data.media_md5 ?? null;
	}

	/** Reply in the same chat. */
	say(text: string, ...mentions: Mention[]) {
		return this.bot.say(this.chat, text, { mentions: ids(mentions) });
	}

	/** Reply with this message quoted above the text (it must still be on screen in WeChat). */
	replyQuote(text: string, ...mentions: Mention[]) {
		return this.bot.say(this.chat, text, { mentions: ids(mentions), quote: this.id });
	}

	/** A voice message's transcript (WeChat's own speech-to-text). */
	async toText(): Promise<string> {
		return (await this.bot.post(`/chats/${encodeURIComponent(this.chat)}/messages/${this.id}/transcribe`)).text;
	}

	/** The file behind an image / video / sticker / file message. */
	download(quality: 'hd' | 'thumb' = 'hd'): Promise<Buffer> {
		return this.bot.bytes(`/media/${encodeURIComponent(this.chat)}/${this.id}`, { quality });
	}
}

export interface SayOptions {
	mentions?: string[];
	quote?: string | number;
}

/** One wxkit service. Events: scan, login, logout, ready, message, error. */
export class Wxkit extends EventEmitter {
	readonly url: string;
	private headers: Record<string, string>;
	private abort?: AbortController;

	constructor(url = 'http://127.0.0.1:8790', token?: string) {
		super();
		this.url = url.replace(/\/$/, '');
		this.headers = token ? { Authorization: `Bearer ${token}` } : {};
		this.on('error', () => undefined); // an 'error' event without listeners must not crash the process
	}

	// -- events ------------------------------------------------------------------------------
	/** Follow /events (reconnecting with backoff) until stop(). Resolves once the loop is running. */
	async start(): Promise<void> {
		this.abort = new AbortController();
		void this.listen(this.abort.signal);
	}

	stop() {
		this.abort?.abort();
	}

	private async listen(signal: AbortSignal) {
		let delay = 1000;
		while (!signal.aborted) {
			try {
				const response = await fetch(`${this.url}/events`, { headers: this.headers, signal });
				if (!response.ok || !response.body) throw new WxkitError(`/events: HTTP ${response.status}`, response.status);
				delay = 1000;
				const reader = response.body.getReader();
				const decoder = new TextDecoder();
				let buffer = '';
				let event = 'message';
				let data: string[] = [];
				for (;;) {
					const { value, done } = await reader.read();
					if (done) break;
					buffer += decoder.decode(value, { stream: true });
					let newline: number;
					while ((newline = buffer.indexOf('\n')) >= 0) {
						const line = buffer.slice(0, newline).replace(/\r$/, '');
						buffer = buffer.slice(newline + 1);
						if (line.startsWith('event:')) event = line.slice(6).trim();
						else if (line.startsWith('data:')) data.push(line.slice(5).trim());
						else if (!line && data.length) {
							this.dispatch(event, JSON.parse(data.join('\n')));
							event = 'message';
							data = [];
						}
					}
				}
			} catch (error) {
				if (signal.aborted) return;
				this.emit('error', { error: `event stream: ${(error as Error).message}` });
			}
			await new Promise((resolve) => setTimeout(resolve, delay));
			delay = Math.min(delay * 2, 30000);
		}
	}

	private dispatch(event: string, data: any) {
		try {
			this.emit(event, event === 'message' ? new Message(this, data) : data);
		} catch (error) {
			this.emit('error', { error: `${event} handler: ${(error as Error).message}` });
		}
	}

	// -- requests ----------------------------------------------------------------------------
	private async request(method: string, path: string, init: { query?: Record<string, string>; json?: unknown; body?: BodyInit } = {}) {
		const url = new URL(this.url + path);
		for (const [k, v] of Object.entries(init.query ?? {})) url.searchParams.set(k, v);
		const headers: Record<string, string> = { ...this.headers };
		let body = init.body;
		if (init.json !== undefined) {
			headers['Content-Type'] = 'application/json';
			body = JSON.stringify(init.json);
		}
		const response = await fetch(url, { method, headers, body });
		if (!response.ok) {
			let detail: any = {};
			try {
				detail = await response.json();
			} catch {
				/* not JSON */
			}
			throw new WxkitError(detail.error ?? detail.detail ?? response.statusText, response.status, detail.code);
		}
		return response;
	}

	async get(path: string, query?: Record<string, string>) {
		return (await this.request('GET', path, { query })).json();
	}

	async post(path: string, json: unknown = {}) {
		return (await this.request('POST', path, { json })).json();
	}

	async bytes(path: string, query?: Record<string, string>): Promise<Buffer> {
		return Buffer.from(await (await this.request('GET', path, { query })).arrayBuffer());
	}

	status() {
		return this.get('/status');
	}

	/** Send text to a contact or group (id, remark or name). In groups, `mentions` are real @s;
	 * `quote` is the id of a message in that chat to reply to. */
	async say(to: string, text: string, options: SayOptions = {}): Promise<Message | null> {
		const body: Record<string, unknown> = { to, text };
		if (options.mentions?.length) body.mentions = options.mentions;
		if (options.quote !== undefined) body.quote = String(options.quote);
		const sent = (await this.post('/send', body)).message;
		return sent ? new Message(this, sent) : null;
	}

	async sayImage(to: string, data: Buffer | Uint8Array, filename = 'image.jpg'): Promise<Message | null> {
		const form = new FormData();
		form.set('to', to);
		form.set('file', new Blob([Uint8Array.from(data)]), filename);
		const sent = (await (await this.request('POST', '/send/image', { body: form })).json()).message;
		return sent ? new Message(this, sent) : null;
	}

	async contacts(query = ''): Promise<Contact[]> {
		const rows = await this.get('/contacts', query ? { q: query } : undefined);
		return rows.map((r: any) => new Contact(this, r.id, r.name ?? '', r.alias ?? ''));
	}

	async rooms(query = ''): Promise<Room[]> {
		const rows = await this.get('/rooms', query ? { q: query } : undefined);
		return rows.map((r: any) => new Room(this, r.id, r.topic ?? ''));
	}

	/** The one group whose id or topic matches `query` (null if none or several). */
	async room(query: string): Promise<Room | null> {
		const all = await this.rooms();
		const exact = all.filter((r) => r.id === query || r.topic === query);
		const found = exact.length ? exact : await this.rooms(query);
		return found.length === 1 ? found[0] : null;
	}

	chats(limit = 100) {
		return this.get('/chats', { limit: String(limit) });
	}

	async messages(chat: string, limit = 50, after?: number): Promise<Message[]> {
		const query: Record<string, string> = { limit: String(limit) };
		if (after !== undefined) query.after = String(after);
		const rows = await this.get(`/chats/${encodeURIComponent(chat)}/messages`, query);
		return rows.map((m: any) => new Message(this, m));
	}

	async clearQuote(chat: string): Promise<boolean> {
		return (await this.post(`/chats/${encodeURIComponent(chat)}/quote/clear`)).cleared;
	}
}
