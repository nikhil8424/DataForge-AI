import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
const styles = cva("btn", {
  variants: { variant: { default: "btn-main", outline: "btn-quiet", danger: "btn-quiet btn-danger", soft: "btn-soft" } },
  defaultVariants: { variant: "default" },
});
export function Button({
  asChild,
  variant,
  className,
  ...props
}: React.ComponentProps<"button"> & { asChild?: boolean; variant?: "default" | "outline" | "danger" | "soft" }) {
  const Component = asChild ? Slot : "button";
  return <Component className={styles({ variant, className })} {...props} />;
}
