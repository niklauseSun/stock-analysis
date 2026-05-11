import { ReportPageClient } from "@/components/ReportPageClient";

type ReportDetailPageProps = {
  params: Promise<{
    reportId: string;
  }>;
};

export default async function ReportDetailPage({ params }: ReportDetailPageProps) {
  const { reportId } = await params;
  return <ReportPageClient reportId={reportId} />;
}
