// Demo data store. All people, phone numbers and CNICs below are fictional.
// It lives in memory, so it resets when the server restarts.
export type User = { username: string; passwordHash: string; shopId: string };
export type Shop = { id: string; name: string; whatsapp: string };
export type Customer = { id: string; shopId: string; name: string; phone: string; cnic: string; balance: number };
export type Message = { id: number; shopId: string; from: "shop" | "assistant"; text: string };

type Store = { users: User[]; shops: Shop[]; customers: Customer[]; messages: Message[] };

const seed = (): Store => ({
  users: [
    { username: "bismillah", shopId: "shop-1", passwordHash: "133153a39e8399999b4a9c1618dfef77:19d54ac2f287d1a7654cbc0cc977b0c1c42df89f1f8e0d01a79490552b7c72c6" },
    { username: "madina", shopId: "shop-2", passwordHash: "9eafc02f4088f35744630fbf22bc6d22:e433368fb36db0504446ee6c6be478c231cf65e8db9a0974eb90c09fa8537b42" },
  ],
  shops: [
    { id: "shop-1", name: "Bismillah Kiryana Store", whatsapp: "920000000001" },
    { id: "shop-2", name: "Madina General Store", whatsapp: "920000000002" },
  ],
  customers: [
    { id: "c1", shopId: "shop-1", name: "Ahmed", phone: "0300-0000001", cnic: "00000-0000001-1", balance: 360 },
    { id: "c2", shopId: "shop-1", name: "Rashida", phone: "0300-0000002", cnic: "00000-0000002-2", balance: 1250 },
    { id: "c3", shopId: "shop-2", name: "Imran", phone: "0300-0000003", cnic: "00000-0000003-3", balance: 4800 },
  ],
  messages: [
    { id: 1, shopId: "shop-1", from: "shop", text: "Ahmed ko 2 kilo cheeni 180 rupay kilo udhaar di" },
    { id: 2, shopId: "shop-1", from: "assistant", text: "Sale recorded: 2 kg sugar x 180 = PKR 360.\nAhmed owes PKR 360." },
  ],
});

// Route Handlers and pages are bundled separately, so share one instance through globalThis.
const g = globalThis as unknown as { __store?: Store };
export const store = (g.__store ??= seed());
