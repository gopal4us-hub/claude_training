"use client";

import { useRouter } from "next/navigation";
import { useCallback } from "react";
import { isGovernanceRequiredError } from "@/lib/api";

/**
 * Every mutating/read call to /api/* other than governance itself can 428
 * with {error_code: "governance_profile_not_selected"} until a governance
 * profile has been chosen for the session (CLAUDE.md section 9). Rather than
 * surfacing that as a raw error, every page should call guard(err) in its
 * catch block: if it was a governance error, the user is sent to the
 * Governance & Region page (the escape hatch) and the page's own error
 * state is left untouched.
 */
export function useGovernanceGuard() {
  const router = useRouter();

  return useCallback(
    (err: unknown): boolean => {
      if (isGovernanceRequiredError(err)) {
        router.push("/governance?required=1");
        return true;
      }
      return false;
    },
    [router]
  );
}
