"use client";

import { Eye, EyeOff } from "lucide-react";
import { useId, useState, type InputHTMLAttributes } from "react";
import { controlClass, describedBy, FieldShell, type FieldTexts } from "@/components/ui/field";

type PasswordFieldProps = FieldTexts & Omit<InputHTMLAttributes<HTMLInputElement>, "type">;

/** A password field with an eye button that shows or hides the text. It starts hidden. */
export function PasswordField({ label, error, hint, className, ...props }: PasswordFieldProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const Icon = visible ? EyeOff : Eye;
  return (
    <FieldShell id={id} label={label} error={error} hint={hint} className={className}>
      <div className="relative">
        <input
          id={id}
          type={visible ? "text" : "password"}
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          // Edge adds its own eye button, which would be a second one.
          className={controlClass(Boolean(error), "h-11 pr-11 md:h-10 [&::-ms-reveal]:hidden")}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy(id, error, hint)}
          {...props}
        />
        <button
          type="button"
          onClick={() => setVisible((current) => !current)}
          aria-label={`${visible ? "Hide" : "Show"} ${label.toLowerCase()}`}
          aria-controls={id}
          className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-control text-foreground-muted hover:text-foreground"
        >
          <Icon aria-hidden className="size-5" />
        </button>
      </div>
    </FieldShell>
  );
}
