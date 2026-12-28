// Local emulator contract tests only. No live credentials or production I/O.
import { initializeApp, deleteApp } from "firebase/app";
import { getAuth, signInAnonymously, connectAuthEmulator } from "firebase/auth";
import {
  getFirestore,
  connectFirestoreEmulator,
  doc,
  setDoc,
  getDoc,
  deleteDoc,
} from "firebase/firestore/lite";
import assert from "node:assert/strict";
const projectId = "demo-cubicmargin";
function client(name) {
  const app = initializeApp({ projectId, apiKey: "demo-key" }, name),
    auth = getAuth(app),
    db = getFirestore(app);
  connectAuthEmulator(auth, "http://127.0.0.1:9099", { disableWarnings: true });
  connectFirestoreEmulator(db, "127.0.0.1", 8080);
  return { app, auth, db };
}
const a = client("first"),
  b = client("second");
try {
  const owner = (await signInAnonymously(a.auth)).user.uid;
  const path =
    "cubicmarginUsers/" + owner + "/scenarios/" + crypto.randomUUID();
  const record = doc(a.db, path),
    other = doc(b.db, path);
  const denied = { code: "permission-denied" };
  await setDoc(record, { payload: "{}" });
  await assert.rejects(
    getDoc(doc(a.db, "users", owner, "scenarios", record.id)),
    denied,
  );
  assert.equal((await getDoc(record)).data().payload, "{}");
  await assert.rejects(getDoc(other), denied);
  await signInAnonymously(b.auth);
  await assert.rejects(getDoc(other), denied);
  await assert.rejects(setDoc(other, { payload: "{}" }), denied);
  await assert.rejects(deleteDoc(other), denied);
  await assert.rejects(setDoc(record, { payload: "X".repeat(2049) }), denied);
  await deleteDoc(record);
  console.log(
    "Firestore emulator verified owner access, payload bounds and cross-user isolation.",
  );
} finally {
  await Promise.all([deleteApp(a.app), deleteApp(b.app)]);
}
