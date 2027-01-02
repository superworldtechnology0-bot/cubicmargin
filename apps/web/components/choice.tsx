"use client";
import { Children, isValidElement, useState } from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "./ui/select";
import { Input } from "./ui/input";
import { cn } from "@/lib/utils";

type OptionProps = { value?: string; children: React.ReactNode };
export function Option({ children }: OptionProps) {
  return <>{children}</>;
}
type ChoiceProps = Pick<
  React.ComponentProps<typeof SelectTrigger>,
  "aria-label" | "aria-busy" | "disabled" | "className" | "children"
> & {
  name?: string;
  required?: boolean;
  value?: string;
  defaultValue?: string;
  onValueChange?: (value: string) => void;
};
export function Choice({
  children,
  name,
  value,
  defaultValue,
  required,
  onValueChange,
  className,
  disabled,
  ...trigger
}: ChoiceProps) {
  const options = Children.toArray(children).filter((el) =>
    isValidElement<OptionProps>(el),
  );
  const [picked, pick] = useState<string>();
  const current =
    value ??
    picked ??
    defaultValue ??
    (options[0]
      ? String(options[0].props.value ?? options[0].props.children)
      : "");
  const empty = "__empty_option__";
  return (
    <>
      <Select
        disabled={disabled}
        required={required}
        value={current || empty}
        onValueChange={(x) => {
          const next = x === empty ? "" : x;
          pick(next);
          onValueChange?.(next);
        }}
      >
        <SelectTrigger
          className={cn(
            "w-full bg-white text-left min-w-0 [&_[data-slot=select-value]]:truncate",
            className,
          )}
          {...trigger}
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent className="max-w-[min(92vw,36rem)]">
          {options.map((el) => {
            const v = String(el.props.value ?? el.props.children);
            return (
              <SelectItem key={v} value={v || empty}>
                {el.props.children}
              </SelectItem>
            );
          })}
        </SelectContent>
      </Select>
      {name && (
        <Input type="hidden" disabled={disabled} name={name} value={current} />
      )}
    </>
  );
}
