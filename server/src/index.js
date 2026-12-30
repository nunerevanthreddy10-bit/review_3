import mongoose from "mongoose";
import { app } from "./app.js";
import { config } from "./config.js";

mongoose.set("sanitizeFilter", true);
await mongoose.connect(config.mongoUri, { serverSelectionTimeoutMS: 15_000 });
app.listen(config.port, () => console.log(`AdmitAI is running on http://localhost:${config.port}`));
