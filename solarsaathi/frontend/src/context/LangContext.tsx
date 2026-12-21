import React, { createContext, useContext } from "react";
import { I18N, type Lang, type TranslationDict } from "../lib/i18n";

interface LangCtxValue {
  lang: Lang;
  t: TranslationDict;
  setLang: (l: Lang) => void;
}

const LangContext = createContext<LangCtxValue>({
  lang: "en",
  t: I18N.en,
  setLang: () => {},
});

export function LangProvider({
  lang,
  setLang,
  children,
}: {
  lang: Lang;
  setLang: (l: Lang) => void;
  children: React.ReactNode;
}) {
  return (
    <LangContext.Provider value={{ lang, t: I18N[lang], setLang }}>
      {children}
    </LangContext.Provider>
  );
}

export function useLang() {
  return useContext(LangContext);
}
