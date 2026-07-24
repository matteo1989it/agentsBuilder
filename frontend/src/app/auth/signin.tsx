import { signIn, useSession } from "next-auth/react";
import { useEffect } from "react";
import { useRouter } from "next/router";

export default function Signin() {
  const router = useRouter();
  const { status } = useSession();
  const { callbackUrl } = router.query;

  useEffect(() => {
    if (status === "unauthenticated") {
      signIn("logto");
      return;
    } else if (status === "authenticated") {
      if (callbackUrl && typeof callbackUrl === "string") {
        void router.push(callbackUrl);
        return;
      }

      router.push("/");
    }
  }, [status]);

  return <div></div>;
}
