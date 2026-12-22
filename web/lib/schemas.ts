import { z } from "zod";

// strictObject rejects unknown keys, so a request cannot set shopId or balance (mass assignment).
export const newCustomer = z.strictObject({
  name: z.string().trim().min(1).max(60),
  phone: z.string().regex(/^03\d{2}-?\d{7}$/, "Use the form 0300-1234567"),
});

export const newMessage = z.strictObject({
  text: z.string().trim().min(1).max(500),
});
