import { ReportPageClient } from "@/components/ReportPageClient";

type ReportDetailPageProps = {
  params: Promise<{
    id: string;
  }>;
};

export default async function ReportDetailPage({ params }: ReportDetailPageProps) {
  const { id } = await params;
  return <ReportPageClient reportId={id} />;
}
