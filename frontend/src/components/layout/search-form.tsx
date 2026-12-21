"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { SearchInput } from "@/components/ui/field";

/** The search box of the header. Searching opens the product list with ?search=... */
export function SearchForm() {
  const router = useRouter();
  const [text, setText] = useState("");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const search = text.trim().slice(0, 100);
    router.push(search ? `/products?search=${encodeURIComponent(search)}` : "/products");
  }

  return (
    <form onSubmit={onSubmit} role="search" className="relative w-full">
      <SearchInput
        label="Search products"
        placeholder="Search products"
        value={text}
        maxLength={100}
        onChange={(event) => setText(event.target.value)}
        className="pr-11"
      />
      <button
        type="submit"
        aria-label="Search"
        className="absolute top-0 right-0 inline-flex size-11 items-center justify-center text-foreground-muted md:size-10"
      >
        <Search className="size-5" aria-hidden="true" />
      </button>
    </form>
  );
}
