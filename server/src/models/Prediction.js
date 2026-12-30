import mongoose from "mongoose";

const predictionSchema = new mongoose.Schema(
  {
    user: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true },
    target: { type: String, default: "" },
    input: {
      gre: Number, toefl: Number, university_rating: Number, sop: Number, lor: Number, cgpa: Number, research: Number,
    },
    chance: { type: Number, required: true },
    low: Number,
    high: Number,
    base: Number,
    factors: [{ _id: false, feature: String, label: String, value: Number, contribution: Number }],
    warnings: [String],
    modelName: String,
  },
  { timestamps: { createdAt: true, updatedAt: false }, versionKey: false },
);
predictionSchema.index({ user: 1, createdAt: -1 });
predictionSchema.set("toJSON", {
  transform: (_doc, out) => {
    out.id = String(out._id);
    delete out._id;
    delete out.user;
    return out;
  },
});

export const Prediction = mongoose.model("Prediction", predictionSchema);
