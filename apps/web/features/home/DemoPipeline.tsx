import { PipelinePanel } from "@/components/ui/PipelinePanel";
import { BrandSignature } from "@/components/visuals/BrandSignature";
import { DEMO_PIPELINE_STEPS } from "@/features/home/demo-pipeline-media";

export function DemoPipeline() {
  return (
    <div className="space-y-4">
      <PipelinePanel
        steps={DEMO_PIPELINE_STEPS}
        caption="Nous détectons automatiquement les contours et optimisons votre dessin."
        className="border-accent-lime/25"
      />
      <BrandSignature className="block text-center md:text-left" />
    </div>
  );
}
