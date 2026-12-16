import type { Metadata } from "next";
import { DemoWorkspace } from "@/components/demo/DemoWorkspace";

export const metadata: Metadata = {
  title: "Demo",
  description: "Animated replay of two fictional merchant onboardings. No model call.",
};

export default function DemoPage() {
  return <DemoWorkspace />;
}
