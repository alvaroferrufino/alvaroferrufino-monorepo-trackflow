"use client";

import { FormEvent, useState } from "react";

type PasswordFormOptions = {
  confirmationError: string;
  clearNoticeOnSubmit?: boolean;
  onSubmit: (event: FormEvent<HTMLFormElement>) => Promise<void>;
};

/** Shared password-form UI state; endpoint/authentication rules stay in each page. */
export function usePasswordForm({
  confirmationError,
  clearNoticeOnSubmit = false,
  onSubmit,
}: PasswordFormOptions) {
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (clearNoticeOnSubmit) setNotice("");
    if (password !== confirmation) {
      setError(confirmationError);
      return;
    }
    setBusy(true);
    try {
      await onSubmit(event);
    } finally {
      setBusy(false);
    }
  }

  function resetPasswords() {
    setPassword("");
    setConfirmation("");
  }

  return {
    password,
    setPassword,
    confirmation,
    setConfirmation,
    busy,
    error,
    setError,
    notice,
    setNotice,
    handleSubmit,
    resetPasswords,
  };
}