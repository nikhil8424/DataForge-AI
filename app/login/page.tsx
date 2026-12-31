import { Auth } from "../ui/auth";
export const metadata = { title: "Log in" };
export default function Page() {
  return <Auth signup={false} />;
}
