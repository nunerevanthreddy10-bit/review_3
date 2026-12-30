import { Router } from "express";
import mongoose from "mongoose";
import { AppError } from "../errors.js";
import { ml } from "../ml.js";
import { Prediction } from "../models/Prediction.js";
import { writeReport } from "../report.js";
import { predictionSchema } from "../schemas.js";

export const predictions = Router();

/** Finds a prediction only if it belongs to the logged-in student. */
async function own(req) {
  const found = mongoose.isValidObjectId(req.params.id)
    && (await Prediction.findOne({ _id: req.params.id, user: req.user._id }));
  if (!found) throw new AppError(404, "That prediction was not found.");
  return found;
}

predictions.post("/", async (req, res) => {
  const { target, ...input } = predictionSchema.parse(req.body);
  const { model, ...result } = await ml("/predict", input);
  const saved = await Prediction.create({ user: req.user._id, target, input, modelName: model, ...result });
  // Remember the scores so the form is already filled in next time.
  req.user.set({ scores: input });
  await req.user.save();
  res.status(201).json(saved);
});

predictions.get("/", async (req, res) => {
  const page = Math.max(Number.parseInt(req.query.page, 10) || 1, 1);
  const size = 20;
  const mine = { user: req.user._id };
  const [items, total] = await Promise.all([
    Prediction.find(mine).sort({ createdAt: -1, _id: -1 }).skip((page - 1) * size).limit(size),
    Prediction.countDocuments(mine),
  ]);
  res.json({ items, total, page, pages: Math.max(Math.ceil(total / size), 1) });
});

predictions.get("/:id", async (req, res) => res.json(await own(req)));

predictions.get("/:id/report.pdf", async (req, res) => {
  const prediction = await own(req);
  res.type("pdf").attachment(`AdmitAI-report-${prediction.createdAt.toISOString().slice(0, 10)}.pdf`);
  writeReport(res, req.user, prediction);
});

predictions.delete("/:id", async (req, res) => {
  await (await own(req)).deleteOne();
  res.status(204).end();
});
