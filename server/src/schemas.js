import { z } from "zod";

const number = (label, min, max) =>
  z.number({ error: `Enter your ${label}.` })
    .min(min, `${label} must be from ${min} to ${max}.`)
    .max(max, `${label} must be from ${min} to ${max}.`);
const whole = (label, min, max) => number(label, min, max).int(`${label} must be a whole number.`);
const rating = (label) => number(label, 1, 5).multipleOf(0.5, `${label} goes in steps of 0.5.`);

export const studentSchema = z.object({
  gre: whole("GRE score", 260, 340),
  toefl: whole("TOEFL score", 0, 120),
  university_rating: whole("University rating", 1, 5),
  sop: rating("SOP rating"),
  lor: rating("LOR rating"),
  cgpa: number("CGPA", 0, 10),
  research: z.union([z.literal(0), z.literal(1)], { error: "Choose yes or no for research." }),
});

export const predictionSchema = studentSchema.extend({
  target: z.string().trim().max(120, "Keep the name under 120 characters.").default(""),
});

export const profileSchema = z.object({
  name: z.string().trim().min(2, "Enter your name.").max(80, "Keep the name under 80 characters."),
  scores: studentSchema.partial().default({}),
});

const email = z.string().trim().toLowerCase().pipe(z.email("Enter a valid email address."));

export const registerSchema = z.object({
  name: profileSchema.shape.name,
  email,
  // bcrypt only reads the first 72 bytes
  password: z.string().min(8, "Use at least 8 characters.").refine((p) => Buffer.byteLength(p) <= 72, "Use at most 72 characters."),
});

export const loginSchema = z.object({ email, password: z.string().min(1, "Enter your password.").max(200) });

export const sopSchema = z.object({ text: z.string().trim().min(1, "Paste your statement.").max(20000, "Keep the text under 20,000 characters.") });

const optional = (max) => z.string().trim().max(max).nullish().transform((v) => v || null);
export const examSchema = z.object({
  exam: z.enum(["EAMCET", "NEET", "PGCET"], { error: "Choose an exam." }),
  rank: whole("Rank", 1, 3000000),
  category: z.string({ error: "Choose a category." }).min(1, "Choose a category.").max(20),
  gender: optional(20),
  region: optional(60),
  course: optional(200),
  college: optional(100),
  show_beyond: z.boolean().default(false),
  page: z.number().int().min(1).default(1),
});
