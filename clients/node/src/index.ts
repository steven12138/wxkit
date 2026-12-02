/**
 * Node.js client for the wxkit service, with Wechaty's API.
 *
 *   import { WxkitBuilder } from 'wxkit-client';
 *
 *   const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' }); // wxkit serve …
 *   bot.on('message', async (message) => {
 *     if (message.self()) return;
 *     if (message.text() === 'ding') await message.say('dong');
 *     if (message.room() && message.mentionSelf()) await message.replyQuote('在呢', message.talker());
 *   });
 *   await bot.start();
 *
 * HTTP + Server-Sent Events to a local wxkit service; no runtime dependencies (Node 18+ fetch).
 */
import { EventEmitter } from 'node:events';

export class WxkitError extends Error {
	constructor(message: string, public status = 0, public code?: string) {
		super(message);
		this.name = 'WxkitError';
	}
}

/** Same names as wxkit.MessageType (Wechaty's message types). */
export enum MessageType {
	Unknown = 'Unknown',
	Attachment = 'Attachment',
	Audio = 'Audio',
	Contact = 'Contact',
	ChatHistory = 'ChatHistory',
	Emoticon = 'Emoticon',
	Image = 'Image',
	Text = 'Text',
	Location = 'Location',
	MiniProgram = 'MiniProgram',
	GroupNote = 'GroupNote',
	Transfer = 'Transfer',
	RedEnvelope = 'RedEnvelope',
	Recalled = 'Recalled',
	Url = 'Url',
	Video = 'Video',
	Post = 'Post',
	System = 'System',
}

export enum ContactType {
	Unknown = 'Unknown',
	Personal = 'Personal',
	Official = 'Official',
	Corporation = 'Corporation',
}

type Sayable = string | { id: string };
const idOf = (m: Sayable) => (typeof m === 'string' ? m : m.id);

export class Contact {
	constructor(readonly wechaty: Wxkit, readonly id: string, protected _name = '', protected _alias = '', protected _type = 'Personal') {}
	name(): string {
		return this._name || this.id;
	}
	/** Your remark for this contact ('' if none). */
	alias(): string {
		return this._alias;
	}
	type(): ContactType {
		return (Object.values(ContactType) as string[]).includes(this._type) ? (this._type as ContactType) : ContactType.Unknown;
	}
	self(): boolean {
		return Boolean(this.wechaty.currentUserId) && this.id === this.wechaty.currentUserId;
	}
	say(text: string) {
		return this.wechaty.say(this.id, text);
	}
	toString() {
		return `Contact<${this._alias || this.name()}>`;
	}
}

/** A group member, with how they appear in that group. */
export class RoomMember extends Contact {
	readonly groupNick: string;
	constructor(wechaty: Wxkit, data: any) {
		super(wechaty, data.id, data.nick ?? '', data.remark ?? '');
		this.groupNick = data.group_nick ?? '';
	}
}

export class Room {
	constructor(readonly wechaty: Wxkit, readonly id: string, private _topic = '') {}

	topic(): string {
		return this._topic || this.id;
	}

	/** Wechaty's room.say(text, ...mentionList): real @ mentions (members are notified).
	 * A mention is a Contact / RoomMember, a wxid, or a name as WeChat's @ list finds it. */
	say(text: string, ...mentions: Sayable[]) {
		return this.wechaty.say(this.id, text, { mentions: mentions.map(idOf) });
	}

	/** Wechaty's room.memberAll(query): all members, or those matching a name (best first). */
	async memberAll(query?: string): Promise<RoomMember[]> {
		const rows = await this.wechaty.get(`/rooms/${encodeURIComponent(this.id)}/members`, query ? { q: query } : undefined);
		return rows.map((r: any) => new RoomMember(this.wechaty, r));
	}

	/** Wechaty's room.member(query): the one member a name points to (undefined if none or several). */
	async member(query: string): Promise<RoomMember | undefined> {
		const found = await this.memberAll(query);
		return found.length === 1 ? found[0] : undefined;
	}

	toString() {
		return `Room<${this.topic()}>`;
	}
}

export class Message {
	readonly id: string;
	constructor(readonly wechaty: Wxkit, readonly payload: any) {
		this.id = String(payload.id);
	}

	talker(): Contact {
		return new Contact(this.wechaty, this.payload.talker, this.payload.talker_name ?? '');
	}
	room(): Room | undefined {
		return this.payload.room ? new Room(this.wechaty, this.payload.room, this.payload.room_topic ?? '') : undefined;
	}
	/** The chat this message is in: the room, or the other person. */
	conversation(): Contact | Room {
		return this.room() ?? new Contact(this.wechaty, this.payload.chat);
	}
	text(): string {
		return this.payload.text ?? '';
	}
	type(): MessageType {
		return (Object.values(MessageType) as string[]).includes(this.payload.type) ? (this.payload.type as MessageType) : MessageType.Unknown;
	}
	self(): boolean {
		return Boolean(this.payload.self);
	}
	mentionSelf(): boolean {
		return Boolean(this.payload.mention_self);
	}
	/** The message this one quotes, if any. */
	quote(): { talkerId: string; text: string } | undefined {
		return this.payload.quote ? { talkerId: this.payload.quote_talker ?? '', text: this.payload.quote } : undefined;
	}
	date(): Date {
		return new Date((this.payload.timestamp ?? 0) * 1000);
	}
	/** Seconds since the message was sent. */
	age(): number {
		return Math.max(0, Date.now() / 1000 - (this.payload.timestamp ?? 0));
	}

	/** Reply in the same chat. */
	say(text: string, ...mentions: Sayable[]) {
		return this.wechaty.say(this.payload.chat, text, { mentions: mentions.map(idOf) });
	}
	/** Reply with this message quoted above the text (it must still be on screen in WeChat). */
	replyQuote(text: string, ...mentions: Sayable[]) {
		return this.wechaty.say(this.payload.chat, text, { mentions: mentions.map(idOf), quote: this.id });
	}
	/** A voice message's transcript (WeChat's own speech-to-text). */
	async toText(): Promise<string> {
		return (await this.wechaty.post(`/chats/${encodeURIComponent(this.payload.chat)}/messages/${this.id}/transcribe`)).text;
	}
	/** The file behind an image / video / sticker / file message. */
	toFileBox(quality: 'hd' | 'thumb' = 'hd'): Promise<Buffer> {
		return this.wechaty.bytes(`/media/${encodeURIComponent(this.payload.chat)}/${this.id}`, { quality });
	}
	toString() {
		return `Message#${this.type()}<${this.text().slice(0, 30)}>`;
	}
}

class Finder<T extends Contact | Room> {
	constructor(private wechaty: Wxkit, private rooms: boolean) {}

	/** All matches for a name / topic (or everything). */
	async findAll(query?: string | { name?: string; topic?: string }): Promise<T[]> {
		const text = typeof query === 'string' ? query : (this.rooms ? query?.topic : query?.name) ?? '';
		const rows = await this.wechaty.get(this.rooms ? '/rooms' : '/contacts', text ? { q: text } : undefined);
		return rows.map((r: any) =>
			this.rooms ? new Room(this.wechaty, r.id, r.topic ?? '') : new Contact(this.wechaty, r.id, r.name ?? '', r.alias ?? '', r.type ?? 'Personal')
		) as T[];
	}

	/** The one match: an exact id / name / topic first, else the only partial match. */
	async find(query?: string | { name?: string; topic?: string }): Promise<T | undefined> {
		const text = typeof query === 'string' ? query : (this.rooms ? query?.topic : query?.name) ?? '';
		const found = await this.findAll(query);
		const exact = found.filter((x) => x.id === text || (x instanceof Room ? x.topic() === text : x.name() === text || x.alias() === text));
		if (exact.length === 1) return exact[0];
		return found.length === 1 ? found[0] : undefined;
	}
}

export interface SayOptions {
	mentions?: string[];
	quote?: string | number;
}

export interface WxkitOptions {
	/** The wxkit service, default http://127.0.0.1:8790 */
	endpoint?: string;
	/** Bearer token if the service was started with --token */
	token?: string;
}

/** A wxkit service. Events: scan (qrcode, status), login (user), logout (user), ready, message (message), error (error). */
export class Wxkit extends EventEmitter {
	readonly endpoint: string;
	readonly Contact: Finder<Contact>;
	readonly Room: Finder<Room>;
	currentUserId = '';
	private headers: Record<string, string>;
	private abort?: AbortController;

	constructor(options: WxkitOptions = {}) {
		super();
		this.endpoint = (options.endpoint ?? 'http://127.0.0.1:8790').replace(/\/$/, '');
		this.headers = options.token ? { Authorization: `Bearer ${options.token}` } : {};
		this.Contact = new Finder<Contact>(this, false);
		this.Room = new Finder<Room>(this, true);
		this.on('error', () => undefined); // an unhandled 'error' event must not crash the process
	}

	// -- lifecycle ---------------------------------------------------------------------------
	/** Connect and follow events (reconnecting with backoff) until stop(). */
	async start(): Promise<void> {
		const status = await this.status();
		this.currentUserId = status.user?.id ?? '';
		this.abort = new AbortController();
		void this.listen(this.abort.signal);
	}

	async stop(): Promise<void> {
		this.abort?.abort();
	}

	async isLoggedIn(): Promise<boolean> {
		return Boolean((await this.status()).logged_in);
	}

	/** The logged-in account. */
	async currentUser(): Promise<Contact | undefined> {
		const user = (await this.status()).user;
		return user ? new Contact(this, user.id, user.name ?? '') : undefined;
	}

	private async listen(signal: AbortSignal) {
		let delay = 1000;
		while (!signal.aborted) {
			try {
				const response = await fetch(`${this.endpoint}/events`, { headers: this.headers, signal });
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
				this.emit('error', new WxkitError(`event stream: ${(error as Error).message}`));
			}
			await new Promise((resolve) => setTimeout(resolve, delay));
			delay = Math.min(delay * 2, 30000);
		}
	}

	private dispatch(event: string, data: any) {
		try {
			if (event === 'message') this.emit('message', new Message(this, data));
			else if (event === 'scan') this.emit('scan', data.url, data.status);
			else if (event === 'login') {
				this.currentUserId = data.id ?? '';
				this.emit('login', new Contact(this, data.id, data.name ?? ''));
			} else if (event === 'logout') this.emit('logout', new Contact(this, data.id));
			else if (event === 'error') this.emit('error', new WxkitError(data.error ?? String(data)));
			else this.emit(event, data);
		} catch (error) {
			this.emit('error', new WxkitError(`${event} handler: ${(error as Error).message}`));
		}
	}

	// -- requests ----------------------------------------------------------------------------
	private async request(method: string, path: string, init: { query?: Record<string, string>; json?: unknown; body?: BodyInit } = {}) {
		const url = new URL(this.endpoint + path);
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

	/** Low level: GET a service path (JSON). */
	async get(path: string, query?: Record<string, string>) {
		return (await this.request('GET', path, { query })).json();
	}

	/** Low level: POST JSON to a service path. */
	async post(path: string, json: unknown = {}) {
		return (await this.request('POST', path, { json })).json();
	}

	/** Low level: GET a service path as bytes. */
	async bytes(path: string, query?: Record<string, string>): Promise<Buffer> {
		return Buffer.from(await (await this.request('GET', path, { query })).arrayBuffer());
	}

	status(): Promise<any> {
		return this.get('/status');
	}

	/** Send text to a contact or group (a Contact / Room, an id, a remark or a name). In groups,
	 * `mentions` are real @s; `quote` is the id of a message in that chat to reply to. */
	async say(to: Sayable, text: string, options: SayOptions = {}): Promise<Message | undefined> {
		const body: Record<string, unknown> = { to: idOf(to), text };
		if (options.mentions?.length) body.mentions = options.mentions;
		if (options.quote !== undefined) body.quote = String(options.quote);
		const sent = (await this.post('/send', body)).message;
		return sent ? new Message(this, sent) : undefined;
	}

	/** Send a picture (bytes) to a contact or group. */
	async sayImage(to: Sayable, data: Buffer | Uint8Array, filename = 'image.jpg'): Promise<Message | undefined> {
		const form = new FormData();
		form.set('to', idOf(to));
		form.set('file', new Blob([Uint8Array.from(data)]), filename);
		const sent = (await (await this.request('POST', '/send/image', { body: form })).json()).message;
		return sent ? new Message(this, sent) : undefined;
	}

	/** The chat list (most recent first). */
	chats(limit = 100): Promise<any[]> {
		return this.get('/chats', { limit: String(limit) });
	}

	/** Messages of a chat that WeChat has loaded (oldest first); `after`: only newer than this id. */
	async messages(chat: Sayable, limit = 50, after?: number): Promise<Message[]> {
		const query: Record<string, string> = { limit: String(limit) };
		if (after !== undefined) query.after = String(after);
		const rows = await this.get(`/chats/${encodeURIComponent(idOf(chat))}/messages`, query);
		return rows.map((m: any) => new Message(this, m));
	}

	/** Cancel a quote left pending in a chat's input field. */
	async clearQuote(chat: Sayable): Promise<boolean> {
		return (await this.post(`/chats/${encodeURIComponent(idOf(chat))}/quote/clear`)).cleared;
	}
}

/** Wechaty-style builder: `WxkitBuilder.build({ endpoint })`. */
export const WxkitBuilder = {
	build(options: WxkitOptions = {}) {
		return new Wxkit(options);
	},
};

export { Wxkit as Wechaty, WxkitBuilder as WechatyBuilder };
