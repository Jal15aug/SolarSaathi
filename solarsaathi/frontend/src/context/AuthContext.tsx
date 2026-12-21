import React, { createContext, useContext, useEffect, useState } from "react";
import {
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  updateProfile,
  type User,
} from "firebase/auth";
import { api, setApiTokenProvider } from "../lib/api";
import { auth, googleProvider, isFirebaseConfigured } from "../lib/firebase";

export interface VerifiedClaims {
  uid: string;
  email: string;
  email_verified: boolean;
  name: string;
  picture?: string | null;
  is_admin: boolean;
}

interface AuthCtxValue {
  user: User | null;
  idToken: string | null;
  serverClaims: VerifiedClaims | null;
  loading: boolean;
  configured: boolean;
  authModalOpen: boolean;
  openAuthModal: () => void;
  closeAuthModal: () => void;
  signInGoogle: () => Promise<void>;
  signInEmail: (email: string, password: string) => Promise<void>;
  signUpEmail: (name: string, email: string, password: string) => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthCtxValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [idToken, setIdToken] = useState<string | null>(null);
  const [serverClaims, setServerClaims] = useState<VerifiedClaims | null>(null);
  const [loading, setLoading] = useState<boolean>(isFirebaseConfigured);
  const [authModalOpen, setAuthModalOpen] = useState(false);

  useEffect(() => {
    setApiTokenProvider(async () => {
      if (!auth?.currentUser) return null;
      return auth.currentUser.getIdToken();
    });
    if (!auth) {
      setLoading(false);
      return;
    }
    const unsub = onAuthStateChanged(auth, async (u) => {
      setUser(u);
      if (u) {
        try {
          const tok = await u.getIdToken();
          setIdToken(tok);
          const res = await fetch(`${api.baseUrl}/auth/me`, {
            headers: { Authorization: `Bearer ${tok}` },
          });
          if (res.ok) {
            setServerClaims((await res.json()) as VerifiedClaims);
          } else {
            setServerClaims(null);
          }
        } catch {
          setServerClaims(null);
        }
      } else {
        setIdToken(null);
        setServerClaims(null);
      }
      setLoading(false);
    });
    return unsub;
  }, []);

  const signInGoogle = async () => {
    if (!auth) throw new Error("Firebase is not configured.");
    await signInWithPopup(auth, googleProvider);
    setAuthModalOpen(false);
  };

  const signInEmail = async (email: string, password: string) => {
    if (!auth) throw new Error("Firebase is not configured.");
    await signInWithEmailAndPassword(auth, email.trim(), password);
    setAuthModalOpen(false);
  };

  const signUpEmail = async (name: string, email: string, password: string) => {
    if (!auth) throw new Error("Firebase is not configured.");
    const cred = await createUserWithEmailAndPassword(auth, email.trim(), password);
    if (name.trim()) await updateProfile(cred.user, { displayName: name.trim() });
    setAuthModalOpen(false);
  };

  const resetPassword = async (email: string) => {
    if (!auth) throw new Error("Firebase is not configured.");
    await sendPasswordResetEmail(auth, email.trim());
  };

  const logout = async () => {
    if (!auth) return;
    await signOut(auth);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        idToken,
        serverClaims,
        loading,
        configured: isFirebaseConfigured,
        authModalOpen,
        openAuthModal: () => setAuthModalOpen(true),
        closeAuthModal: () => setAuthModalOpen(false),
        signInGoogle,
        signInEmail,
        signUpEmail,
        resetPassword,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
