import { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import Layout from "@/components/Layout";
import api from "@/lib/api";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import {
  ComposedChart, Line, Scatter, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, LineChart, ScatterChart,
} from "recharts";
import {
  Play, Download, Loader2, CheckCircle2, AlertCircle,
  ArrowLeft, Trash2, Trophy,
} from "lucide-react";
import { toast } from "sonner";

const MODEL_COLORS = {
  "1-Compartment": "#EC4899",
  "2-Compartment": "#F59E0B",
  "3-Compartment": "#10B981",
  "Neural ODE": "#6366F1",
};

const STATUS_MAP = {
  created: { label: "Created", variant: "secondary" },
  data_loaded: { label: "Data Loaded", variant: "secondary" },
  fitting: { label: "Fitting...", variant: "default" },
  completed: { label: "Completed", variant: "default" },
  failed: { label: "Failed", variant: "destructive" },
};

// ================================
// Data Tab
// ================================
function DataTab({ project }) {
  if (!project?.data) {
    return <p className="text-muted-foreground text-sm">No data loaded yet.</p>;
  }
  const { times, concentrations } = project.data;
  const chartData = times.map((t, i) => ({ time: t, concentration: concentrations[i] }));
  const stats = {
    n: times.length,
    tMin: Math.min(...times).toFixed(2),
    tMax: Math.max(...times).toFixed(2),
    cMin: Math.min(...concentrations).toFixed(3),
    cMax: Math.max(...concentrations).toFixed(3),
    cMean: (concentrations.reduce((a, b) => a + b, 0) / concentrations.length).toFixed(3),
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="data-tab">
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: "N Points", value: stats.n },
          { label: "T Min", value: stats.tMin },
          { label: "T Max", value: stats.tMax },
          { label: "C Min", value: stats.cMin },
          { label: "C Max", value: stats.cMax },
          { label: "C Mean", value: stats.cMean },
        ].map((s) => (
          <Card key={s.label}>
            <CardContent className="p-3">
              <p className="label-mono mb-1">{s.label}</p>
              <p className="text-lg font-semibold font-mono">{s.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader><CardTitle className="text-sm">Concentration-Time Data</CardTitle></CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="time" type="number" name="Time" label={{ value: "Time (h)", position: "bottom", offset: 0, style: { fontSize: 12 } }} />
              <YAxis dataKey="concentration" type="number" name="Conc" label={{ value: "Conc (mg/L)", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 12 } }} />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} />
              <Scatter data={chartData} fill="hsl(var(--foreground))" r={4} />
            </ScatterChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-sm">Raw Data</CardTitle></CardHeader>
        <CardContent>
          <div className="max-h-64 overflow-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="font-mono text-xs">#</TableHead>
                  <TableHead className="font-mono text-xs">Time (h)</TableHead>
                  <TableHead className="font-mono text-xs">Conc (mg/L)</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {times.map((t, i) => (
                  <TableRow key={i}>
                    <TableCell className="font-mono text-xs">{i + 1}</TableCell>
                    <TableCell className="font-mono text-xs">{t}</TableCell>
                    <TableCell className="font-mono text-xs">{concentrations[i]}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

// ================================
// Configure Tab
// ================================
function ConfigureTab({ project, onFit, fitting }) {
  const [route, setRoute] = useState(project?.route || "iv");
  const [dose, setDose] = useState(project?.dose?.toString() || "100");
  const [models, setModels] = useState(["1-compartment", "2-compartment", "neural_ode"]);
  const [epochs, setEpochs] = useState(500);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const toggleModel = (model) => {
    setModels((prev) => prev.includes(model) ? prev.filter((m) => m !== model) : [...prev, model]);
  };

  const handleFit = () => {
    if (models.length === 0) {
      toast.error("Select at least one model");
      return;
    }
    onFit({ route, dose: parseFloat(dose), models, neural_ode_epochs: epochs, neural_ode_lr: 0.01, neural_ode_hidden: 32 });
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="configure-tab">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader><CardTitle className="text-sm">Administration</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Route</Label>
              <Select value={route} onValueChange={setRoute}>
                <SelectTrigger data-testid="route-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="iv">IV Bolus</SelectItem>
                  <SelectItem value="oral">Oral</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Dose (mg)</Label>
              <Input
                type="number"
                value={dose}
                onChange={(e) => setDose(e.target.value)}
                data-testid="dose-input"
                step="any"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="text-sm">Models to Fit</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {[
              { id: "1-compartment", label: "1-Compartment Model", desc: "Single exponential decay" },
              { id: "2-compartment", label: "2-Compartment Model", desc: "Bi-exponential (distribution + elimination)" },
              { id: "neural_ode", label: "Neural ODE", desc: "Neural network-parameterized ODE" },
            ].map((m) => (
              <div key={m.id} className="flex items-start gap-3 p-2 rounded-md hover:bg-accent/50 transition-colors">
                <Checkbox
                  id={m.id}
                  checked={models.includes(m.id)}
                  onCheckedChange={() => toggleModel(m.id)}
                  data-testid={`model-checkbox-${m.id}`}
                />
                <label htmlFor={m.id} className="cursor-pointer">
                  <p className="text-sm font-medium leading-none">{m.label}</p>
                  <p className="text-xs text-muted-foreground mt-1">{m.desc}</p>
                </label>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {models.includes("neural_ode") && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm">Neural ODE Settings</CardTitle>
              <div className="flex items-center gap-2">
                <Label htmlFor="advanced" className="text-xs text-muted-foreground">Advanced</Label>
                <Switch id="advanced" checked={showAdvanced} onCheckedChange={setShowAdvanced} data-testid="advanced-toggle" />
              </div>
            </div>
          </CardHeader>
          {showAdvanced && (
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label className="text-xs">Training Epochs</Label>
                  <Input type="number" value={epochs} onChange={(e) => setEpochs(parseInt(e.target.value) || 500)} data-testid="epochs-input" />
                </div>
                <div className="space-y-2">
                  <Label className="text-xs">Hidden Dimension</Label>
                  <Input type="number" value={32} disabled data-testid="hidden-dim-input" />
                </div>
              </div>
            </CardContent>
          )}
        </Card>
      )}

      <div className="flex justify-end">
        <Button onClick={handleFit} disabled={fitting || !project?.data} size="lg" data-testid="fit-models-button">
          {fitting ? (
            <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Fitting Models...</>
          ) : (
            <><Play className="mr-2 h-4 w-4" />Run Model Fitting</>
          )}
        </Button>
      </div>
    </div>
  );
}

// ================================
// Results Tab
// ================================
function ResultsTab({ project }) {
  const results = project?.results;
  if (!results) return <p className="text-muted-foreground text-sm">No results available.</p>;

  const successful = results.models.filter((m) => m.success);
  const failed = results.models.filter((m) => !m.success);

  // Build concentration-time chart data
  const predData = {};
  successful.forEach((m) => {
    predData[m.model_name] = m.prediction_times.map((t, i) => ({ time: t, [m.model_name]: m.predictions[i] }));
  });
  const obsData = results.data.times.map((t, i) => ({ time: t, observed: results.data.concentrations[i] }));

  // Build GOF data per model
  const gofByModel = {};
  successful.forEach((m) => {
    gofByModel[m.model_name] = m.observed_predictions.map((pred, i) => ({
      predicted: pred,
      observed: results.data.concentrations[i],
    }));
  });

  // Build residual data per model
  const resByModel = {};
  successful.forEach((m) => {
    resByModel[m.model_name] = m.residuals.map((r, i) => ({
      time: results.data.times[i],
      residual: r,
    }));
  });

  const handleDownload = () => {
    const data = JSON.stringify(results, null, 2);
    const blob = new Blob([data], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${project.name.replace(/\s+/g, "_")}_results.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Results downloaded");
  };

  const handleDownloadCSV = () => {
    let csv = "Model,AIC,BIC,RMSE,R_squared,MAE,N_Parameters\n";
    successful.forEach((m) => {
      const met = m.metrics;
      csv += `${m.model_name},${met.aic},${met.bic},${met.rmse},${met.r_squared},${met.mae},${met.n_parameters}\n`;
    });
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${project.name.replace(/\s+/g, "_")}_metrics.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Metrics CSV downloaded");
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="results-tab">
      {/* Best model banner */}
      {results.best_model && (
        <Card className="border-primary/30 bg-primary/5">
          <CardContent className="flex items-center gap-3 p-4">
            <Trophy className="h-5 w-5 text-primary" />
            <div>
              <p className="text-sm font-medium">
                Best Model: <span className="text-primary font-bold">{results.best_model}</span>
              </p>
              <p className="text-xs text-muted-foreground">Based on Akaike Information Criterion (AIC)</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Metrics comparison table */}
      <Card>
        <CardHeader><CardTitle className="text-sm">Model Comparison</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="font-mono text-xs">Model</TableHead>
                <TableHead className="font-mono text-xs text-right">AIC</TableHead>
                <TableHead className="font-mono text-xs text-right">BIC</TableHead>
                <TableHead className="font-mono text-xs text-right">RMSE</TableHead>
                <TableHead className="font-mono text-xs text-right">R²</TableHead>
                <TableHead className="font-mono text-xs text-right">MAE</TableHead>
                <TableHead className="font-mono text-xs text-right">Params</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {successful.map((m) => (
                <TableRow key={m.model_name} data-testid={`metrics-row-${m.model_name}`}>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <div className="h-3 w-3 rounded-full" style={{ backgroundColor: MODEL_COLORS[m.model_name] }} />
                      <span className="text-sm font-medium">{m.model_name}</span>
                      {m.model_name === results.best_model && <Badge variant="default" className="text-xs ml-1">Best</Badge>}
                    </div>
                  </TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.aic.toFixed(2)}</TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.bic.toFixed(2)}</TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.rmse.toFixed(4)}</TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.r_squared.toFixed(4)}</TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.mae.toFixed(4)}</TableCell>
                  <TableCell className="font-mono text-xs text-right">{m.metrics.n_parameters}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {failed.length > 0 && (
            <div className="mt-3 text-xs text-destructive">
              {failed.map((m) => <p key={m.model_name}>{m.model_name}: {m.error}</p>)}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Concentration-Time Plot */}
      <Card>
        <CardHeader><CardTitle className="text-sm">Concentration-Time Overlay</CardTitle></CardHeader>
        <CardContent className="chart-container">
          <ResponsiveContainer width="100%" height={380}>
            <ComposedChart margin={{ top: 10, right: 20, bottom: 30, left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="time" type="number" domain={["dataMin", "dataMax"]} label={{ value: "Time (h)", position: "bottom", offset: 10, style: { fontSize: 12 } }} />
              <YAxis label={{ value: "Concentration (mg/L)", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 12 } }} />
              <Tooltip />
              <Legend verticalAlign="top" height={36} />
              <Scatter data={obsData} dataKey="observed" name="Observed" fill="hsl(var(--foreground))" r={5} legendType="circle" />
              {successful.map((m) => (
                <Line
                  key={m.model_name}
                  data={predData[m.model_name]}
                  dataKey={m.model_name}
                  name={m.model_name}
                  stroke={MODEL_COLORS[m.model_name]}
                  dot={false}
                  strokeWidth={2}
                  type="monotone"
                  legendType="line"
                />
              ))}
            </ComposedChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* GOF and Residual plots */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* GOF */}
        <Card>
          <CardHeader><CardTitle className="text-sm">Goodness of Fit (Observed vs Predicted)</CardTitle></CardHeader>
          <CardContent className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <ScatterChart margin={{ top: 10, right: 20, bottom: 30, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="predicted" type="number" name="Predicted" label={{ value: "Predicted", position: "bottom", offset: 10, style: { fontSize: 11 } }} />
                <YAxis dataKey="observed" type="number" name="Observed" label={{ value: "Observed", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 11 } }} />
                <Tooltip />
                <Legend verticalAlign="top" height={36} />
                {successful.map((m) => (
                  <Scatter key={m.model_name} data={gofByModel[m.model_name]} name={m.model_name} fill={MODEL_COLORS[m.model_name]} r={4} />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Residuals */}
        <Card>
          <CardHeader><CardTitle className="text-sm">Residuals vs Time</CardTitle></CardHeader>
          <CardContent className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <ScatterChart margin={{ top: 10, right: 20, bottom: 30, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="time" type="number" name="Time" label={{ value: "Time (h)", position: "bottom", offset: 10, style: { fontSize: 11 } }} />
                <YAxis dataKey="residual" type="number" name="Residual" label={{ value: "Residual", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 11 } }} />
                <Tooltip />
                <Legend verticalAlign="top" height={36} />
                {successful.map((m) => (
                  <Scatter key={m.model_name} data={resByModel[m.model_name]} name={m.model_name} fill={MODEL_COLORS[m.model_name]} r={4} />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Neural ODE Training Loss */}
      {successful.find((m) => m.type === "neural_ode" && m.training_loss) && (
        <Card>
          <CardHeader><CardTitle className="text-sm">Neural ODE Training Loss</CardTitle></CardHeader>
          <CardContent className="chart-container">
            <ResponsiveContainer width="100%" height={250}>
              <LineChart
                data={successful.find((m) => m.type === "neural_ode").training_loss.map((l, i) => ({ epoch: i + 1, loss: l }))}
                margin={{ top: 10, right: 20, bottom: 30, left: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="epoch" label={{ value: "Epoch", position: "bottom", offset: 10, style: { fontSize: 11 } }} />
                <YAxis label={{ value: "MSE Loss", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 11 } }} />
                <Tooltip />
                <Line dataKey="loss" stroke="#6366F1" dot={false} strokeWidth={1.5} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {/* Download */}
      <div className="flex gap-3">
        <Button onClick={handleDownload} variant="outline" data-testid="download-json-button">
          <Download className="mr-2 h-4 w-4" />
          Download JSON
        </Button>
        <Button onClick={handleDownloadCSV} variant="outline" data-testid="download-csv-button">
          <Download className="mr-2 h-4 w-4" />
          Download Metrics CSV
        </Button>
      </div>
    </div>
  );
}

// ================================
// Main ProjectDetail
// ================================
export default function ProjectDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("data");
  const [fitting, setFitting] = useState(false);

  const fetchProject = useCallback(() => {
    api.get(`/projects/${id}`)
      .then((res) => {
        setProject(res.data);
        setFitting(res.data.status === "fitting");
      })
      .catch(() => {
        toast.error("Project not found");
        navigate("/");
      })
      .finally(() => setLoading(false));
  }, [id, navigate]);

  useEffect(() => { fetchProject(); }, [fetchProject]);

  // Poll while fitting
  useEffect(() => {
    if (project?.status !== "fitting") return;
    const interval = setInterval(fetchProject, 3000);
    return () => clearInterval(interval);
  }, [project?.status, fetchProject]);

  // Auto-switch to results on completion
  useEffect(() => {
    if (project?.status === "completed" && activeTab === "configure") {
      setActiveTab("results");
      toast.success("Model fitting completed!");
    }
    if (project?.status === "failed") {
      toast.error("Model fitting failed: " + (project.error || "Unknown error"));
    }
  }, [project?.status, activeTab]);

  const handleFit = async (config) => {
    try {
      setFitting(true);
      await api.post(`/projects/${id}/fit`, config);
      toast.info("Fitting started... this may take a minute.");
      setActiveTab("configure");
      setTimeout(fetchProject, 1000);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to start fitting");
      setFitting(false);
    }
  };

  const handleDelete = async () => {
    try {
      await api.delete(`/projects/${id}`);
      toast.success("Project deleted");
      navigate("/");
    } catch {
      toast.error("Failed to delete project");
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-4 w-48" />
          <Skeleton className="h-96 w-full" />
        </div>
      </Layout>
    );
  }

  if (!project) return null;

  const statusInfo = STATUS_MAP[project.status] || STATUS_MAP.created;

  return (
    <Layout title={project.name}>
      <div className="animate-fade-in">
        {/* Header */}
        <div className="flex items-start justify-between mb-6">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={() => navigate("/")} className="h-8 w-8" data-testid="back-button">
              <ArrowLeft className="h-4 w-4" />
            </Button>
            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight" data-testid="project-title">{project.name}</h1>
                <Badge variant={statusInfo.variant} data-testid="project-status" className={project.status === "fitting" ? "animate-pulse" : ""}>
                  {project.status === "fitting" && <Loader2 className="mr-1 h-3 w-3 animate-spin" />}
                  {project.status === "completed" && <CheckCircle2 className="mr-1 h-3 w-3" />}
                  {project.status === "failed" && <AlertCircle className="mr-1 h-3 w-3" />}
                  {statusInfo.label}
                </Badge>
              </div>
              {project.description && <p className="text-sm text-muted-foreground mt-1">{project.description}</p>}
              <div className="flex gap-3 mt-1 text-xs text-muted-foreground">
                {project.data_source && <span className="font-mono">Data: {project.data_source}</span>}
                {project.dose && <span className="font-mono">Dose: {project.dose} mg</span>}
                {project.route && <span className="font-mono">Route: {project.route.toUpperCase()}</span>}
              </div>
            </div>
          </div>
          <Button variant="ghost" size="icon" onClick={handleDelete} className="text-destructive h-8 w-8" data-testid="delete-project-button">
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="mb-6">
            <TabsTrigger value="data" data-testid="tab-data">Data</TabsTrigger>
            <TabsTrigger value="configure" data-testid="tab-configure">Configure & Fit</TabsTrigger>
            <TabsTrigger value="results" disabled={!project.results} data-testid="tab-results">
              Results {project.results && <CheckCircle2 className="ml-1 h-3 w-3" />}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="data"><DataTab project={project} /></TabsContent>
          <TabsContent value="configure"><ConfigureTab project={project} onFit={handleFit} fitting={fitting} /></TabsContent>
          <TabsContent value="results"><ResultsTab project={project} /></TabsContent>
        </Tabs>
      </div>
    </Layout>
  );
}
