import mongoose from "mongoose";

const userSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    email: { type: String, required: true, unique: true },
    passwordHash: { type: String, required: true, select: false },
    scores: {
      gre: Number, toefl: Number, university_rating: Number, sop: Number, lor: Number, cgpa: Number, research: Number,
    },
  },
  { timestamps: true },
);

userSchema.methods.toPublic = function toPublic() {
  const { _id, ...scores } = this.scores?.toObject?.() ?? {};
  return { id: this.id, name: this.name, email: this.email, scores };
};

export const User = mongoose.model("User", userSchema);
