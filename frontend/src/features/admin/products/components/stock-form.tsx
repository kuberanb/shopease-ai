"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/field";
import { Card } from "@/components/ui/page-header";
import { useChangeStockMutation } from "@/features/admin/products/api";
import { stockChangeSchema, type StockChangeValues } from "@/features/admin/products/schemas";
import { applyApiErrors } from "@/lib/forms";
import type { ApiError } from "@/types/api";

/**
 * Stock is changed by a DIFFERENCE ("add 25", "take away 3"), never set to a new total.
 * If a customer buys at the same moment, a new total would overwrite that sale.
 */
export function StockForm({ productId, stock }: { productId: string; stock: number }) {
  const [changeStock] = useChangeStockMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<StockChangeValues>({ resolver: zodResolver(stockChangeSchema) as never });

  async function onSubmit(values: StockChangeValues) {
    setFormError(null);
    try {
      await changeStock({ id: productId, change: Number(values.change) }).unwrap();
      toast.success("Stock updated");
      reset({ change: "" as unknown as number });
    } catch (caught) {
      setFormError(applyApiErrors(caught as ApiError, setError, ["change"]));
    }
  }

  return (
    <Card className="space-y-3">
      <h2 className="text-lg font-semibold">Stock</h2>
      <p className="text-sm">
        In stock now: <strong>{stock}</strong>
      </p>
      <form
        onSubmit={handleSubmit(onSubmit)}
        method="post"
        noValidate
        className="flex max-w-md flex-wrap items-start gap-3"
      >
        {formError ? (
          <Alert tone="danger" className="w-full">
            {formError}
          </Alert>
        ) : null}
        <TextField
          label="Add or take away"
          type="number"
          inputMode="numeric"
          placeholder="25 or -3"
          hint="A minus takes items away."
          className="min-w-40 flex-1"
          error={errors.change?.message}
          {...register("change")}
        />
        <Button type="submit" loading={isSubmitting} className="mt-6">
          Change stock
        </Button>
      </form>
    </Card>
  );
}
