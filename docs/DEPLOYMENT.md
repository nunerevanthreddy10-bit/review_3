# Put AdmitAI online for free

You need a GitHub account, a [Render](https://render.com) account and your MongoDB Atlas cluster. The whole app runs as one Render web service, so there is only one address.

## 1. Atlas

1. **Database Access:** create a user for the app with the role **Read and write to any database**. Use a new password that has never been shared.
2. **Network Access:** choose **Allow access from anywhere** (`0.0.0.0/0`). Free Render services do not have a fixed address of their own. The password then protects the database, so make it long.
3. **Connect > Drivers:** copy the connection string. Put the password in it and add the database name `admitai3` before any `?`:
   `mongodb+srv://USER:PASSWORD@CLUSTER.mongodb.net/admitai3`
   If the password has symbols, encode them (for example `@` becomes `%40`).

## 2. GitHub

Put this folder in its own repository. The `.gitignore` file keeps `.env` out. Check on GitHub that `.env` is not there.

## 3. Render

1. Choose **New > Blueprint** and connect the repository. Render reads `render.yaml`.
2. Paste the connection string when it asks for `MONGODB_URI`. It creates the other two secrets itself.
3. Choose **Apply** and wait for the build. The address looks like `https://admitai-review-3.onrender.com`; Render adds letters if the name is taken.
4. Open the address, create an account and make one estimate.

## What to expect from the free plan

- The site sleeps after 15 minutes without visitors, and the next visit takes about a minute. Open it before a demo.
- The service has 512 MB of memory. In our test the model service used about 190 MB.

Render's limits can change. See https://render.com/docs/free.
