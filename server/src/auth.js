import jwt from "jsonwebtoken";
import { config } from "./config.js";
import { AppError } from "./errors.js";
import { User } from "./models/User.js";

const COOKIE = "admitai_session";
const DAYS = 7;
const cookieOptions = { httpOnly: true, sameSite: "strict", secure: config.production, path: "/" };

/** The browser keeps the token in a cookie that page scripts cannot read. Postman can use the returned token. */
export function startSession(res, user) {
  const token = jwt.sign({}, config.jwtSecret, { subject: user.id, expiresIn: `${DAYS}d` });
  res.cookie(COOKIE, token, { ...cookieOptions, maxAge: DAYS * 24 * 60 * 60 * 1000 });
  return token;
}

export const endSession = (res) => res.clearCookie(COOKIE, cookieOptions);

export async function requireUser(req, _res, next) {
  const header = req.get("authorization") ?? "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : req.cookies[COOKIE];
  let id;
  try {
    id = jwt.verify(token ?? "", config.jwtSecret, { algorithms: ["HS256"] }).sub;
  } catch {
    throw new AppError(401, "Please log in.");
  }
  req.user = await User.findById(id);
  if (!req.user) throw new AppError(401, "Please log in.");
  next();
}
