import { useState, useEffect } from "react";
import api from "@/lib/api";
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { ChevronDown, ChevronUp, Download, Shield, CheckCircle2, AlertTriangle } from "lucide-react";
import { toast } from "sonner";

const RISK_COLORS = { low: "default", medium: "secondary", high: "destructive" };

function StepCard({ step }) {
  const [open, setOpen] = useState(false);
  return (
    <Card data-testid={`fda-step-${step.number}`} className="transition-all">
      <CardHeader className="cursor-pointer" onClick={() => setOpen(!open)}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-sm shrink-0">
              {step.number}
            </div>
            <div>
              <CardTitle className="text-sm">{step.title}</CardTitle>
              <CardDescription className="text-xs mt-0.5">{step.subtitle}</CardDescription>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant={RISK_COLORS[step.risk_level]} className="text-xs">
              {step.risk_level === "low" ? <CheckCircle2 className="h-3 w-3 mr-1" /> : <AlertTriangle className="h-3 w-3 mr-1" />}
              {step.risk_level}
            </Badge>
            {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </div>
        </div>
      </CardHeader>
      {open && (
        <CardContent className="pt-0">
          <Separator className="mb-4" />
          <ul className="space-y-2">
            {step.content.map((c, i) => (
              <li key={i} className="text-sm text-muted-foreground leading-relaxed flex items-start gap-2">
                <span className="text-primary mt-1.5 text-xs">--</span>
                <span>{c}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      )}
    </Card>
  );
}

export default function FDAReport({ projectId }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`/projects/${projectId}/fda-report`)
      .then((res) => setReport(res.data))
      .catch(() => toast.error("Failed to load FDA report"))
      .finally(() => setLoading(false));
  }, [projectId]);

  if (loading) return <div className="space-y-4">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-24 w-full" />)}</div>;
  if (!report) return <p className="text-sm text-muted-foreground">No report available. Complete model fitting first.</p>;

  const handleDownload = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${report.project_name}_FDA_Credibility_Report.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Report downloaded");
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="fda-tab">
      <Card className="border-primary/20 bg-primary/5">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <Shield className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div>
              <p className="text-sm font-medium">{report.title}</p>
              <p className="text-xs text-muted-foreground mt-1">{report.subtitle}</p>
              <div className="flex gap-4 mt-3 text-xs">
                <span className="font-mono">Models: {report.summary.models_evaluated}</span>
                <span className="font-mono">Best: {report.summary.best_model}</span>
                <span className="font-mono">R² = {report.summary.best_r_squared}</span>
                <span className="font-mono">Data: {report.summary.data_points} pts</span>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="space-y-3">
        {report.steps.map((step) => (
          <StepCard key={step.number} step={step} />
        ))}
      </div>

      <div className="flex gap-3">
        <Button onClick={handleDownload} variant="outline" data-testid="download-fda-report">
          <Download className="mr-2 h-4 w-4" />
          Download FDA Report
        </Button>
      </div>
    </div>
  );
}
