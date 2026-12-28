import { getApps, initializeApp } from "firebase/app";
import {
  getAuth,
  connectAuthEmulator,
  onAuthStateChanged,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  sendPasswordResetEmail,
  sendEmailVerification,
  signOut,
  type User,
} from "firebase/auth";
import {
  getFirestore,
  connectFirestoreEmulator,
  collection,
  doc,
  setDoc,
  getDocs,
  deleteDoc,
} from "firebase/firestore/lite";
import { recordSchema, type Scenario } from "./margin";
const app =
  getApps()[0] ??
  initializeApp({
    projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
    apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
    authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
  });
const auth = getAuth(app),
  db = getFirestore(app);
if (
  process.env.NODE_ENV === "development" &&
  process.env.NEXT_PUBLIC_USE_EMULATORS === "true" &&
  !auth.emulatorConfig
) {
  connectAuthEmulator(auth, "http://127.0.0.1:9099", { disableWarnings: true });
  connectFirestoreEmulator(db, "127.0.0.1", 8080);
}
export const observe = (cb: (user: User | null) => void) =>
  onAuthStateChanged(auth, cb);
export const login = (email: string, password: string) =>
  signInWithEmailAndPassword(auth, email, password);
export const logout = () => signOut(auth);
export const reset = (email: string) => sendPasswordResetEmail(auth, email);
export const register = (email: string, password: string) =>
  createUserWithEmailAndPassword(auth, email, password);
export const verify = (user: User) => sendEmailVerification(user);
const records = (user: User) =>
  collection(db, "cubicmarginUsers", user.uid, "scenarios");
export async function list(user: User) {
  const snapshot = await getDocs(records(user));
  return snapshot.docs.flatMap((d) => {
    try {
      const result = recordSchema.safeParse(JSON.parse(d.data().payload));
      return result.success && result.data.id === d.id ? [result.data] : [];
    } catch {
      return [];
    }
  });
}
export function write(user: User, s: Scenario) {
  return setDoc(doc(records(user), s.id), {
    payload: JSON.stringify(recordSchema.parse(s)),
  });
}
export function remove(user: User, id: string) {
  return deleteDoc(doc(records(user), id));
}
