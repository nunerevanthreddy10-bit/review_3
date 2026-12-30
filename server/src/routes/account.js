import bcrypt from "bcryptjs";
import { Router } from "express";
import { rateLimit } from "express-rate-limit";
import { endSession, requireUser, startSession } from "../auth.js";
import { AppError } from "../errors.js";
import { User } from "../models/User.js";
import { loginSchema, profileSchema, registerSchema } from "../schemas.js";

export const account = Router();

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  skipSuccessfulRequests: true,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Too many attempts. Please wait 15 minutes and try again." },
});
const dummyHash = bcrypt.hashSync("no such user", 11);

account.post("/register", limiter, async (req, res) => {
  const { name, email, password } = registerSchema.parse(req.body);
  const passwordHash = await bcrypt.hash(password, 11);
  let user;
  try {
    user = await User.create({ name, email, passwordHash });
  } catch (err) {
    if (err.code === 11000) throw new AppError(409, "An account with this email already exists. Log in instead.");
    throw err;
  }
  res.status(201).json({ token: startSession(res, user), user: user.toPublic() });
});

account.post("/login", limiter, async (req, res) => {
  const { email, password } = loginSchema.parse(req.body);
  const user = await User.findOne({ email }).select("+passwordHash");
  // Compare even when there is no such user, so the response time does not reveal it.
  const ok = await bcrypt.compare(password, user?.passwordHash ?? dummyHash);
  if (!user || !ok) throw new AppError(401, "The email or password is wrong.");
  res.json({ token: startSession(res, user), user: user.toPublic() });
});

account.post("/logout", (_req, res) => {
  endSession(res);
  res.status(204).end();
});

account.get("/me", requireUser, (req, res) => res.json({ user: req.user.toPublic() }));

account.put("/me", requireUser, async (req, res) => {
  const { name, scores } = profileSchema.parse(req.body);
  req.user.set({ name, scores });
  await req.user.save();
  res.json({ user: req.user.toPublic() });
});
