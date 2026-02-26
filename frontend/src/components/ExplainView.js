import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ComposedChart, Line } from "recharts";
import { Brain, Cog, Info } from "lucide-react";

export default function ExplainView({ project }) {
  const results = project?.results;
  if (!results) return null;

  const nodeModel = results.models.find((m) => m.type === "neural_ode" && m.success);
  const classicalModels = results.models.filter((m) => m.type === "classical" && m.success);

  const decomp = nodeModel?.decomposition;
  const decomData = decomp
    ? decomp.times.map((t, i) => ({
        time: t,
        full: decomp.full[i],
        mechanistic: decomp.mechanistic[i],
        neural: decomp.neural_contribution[i],
      }))
    : [];

  const params = nodeModel?.parameters || {};

  return (
    <div className="space-y-6 animate-fade-in" data-testid="explain-tab">
      {/* Overview */}
      <Card className="border-primary/20 bg-primary/5">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <Brain className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div>
              <p className="text-sm font-medium mb-1">Hybrid Neural ODE Explainability</p>
              <p className="text-xs text-muted-foreground leading-relaxed">
                The hybrid approach combines a <strong>mechanistic skeleton</strong> (known PK compartmental equations)
                with a <strong>neural augmentation</strong> that learns unknown dynamics. The decomposition below shows
                how much each component contributes to the final prediction at every time point.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* PK Parameters */}
      {nodeModel && (
        <Card>
          <CardHeader><CardTitle className="text-sm flex items-center gap-2"><Cog className="h-4 w-4" /> Learned PK Parameters</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {Object.entries(params).map(([key, val]) => (
                <div key={key} className="p-3 rounded-lg bg-muted/50">
                  <p className="label-mono mb-1">{key}</p>
                  <p className="text-lg font-semibold font-mono">{typeof val === "number" ? val.toFixed(4) : val}</p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {key === "ke" && "Elimination rate constant (1/h)"}
                    {key === "ka" && "Absorption rate constant (1/h)"}
                    {key === "V" && "Volume of distribution (L)"}
                    {key === "CL" && "Clearance (L/h)"}
                    {key === "t_half" && "Elimination half-life (h)"}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Mechanistic Decomposition */}
      {decomData.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-sm">Mechanistic vs Neural Contribution</CardTitle></CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={350}>
              <ComposedChart data={decomData} margin={{ top: 10, right: 20, bottom: 30, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="time" type="number" label={{ value: "Time (h)", position: "bottom", offset: 10, style: { fontSize: 11 } }} />
                <YAxis label={{ value: "Concentration (mg/L)", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 11 } }} />
                <Tooltip />
                <Legend verticalAlign="top" height={36} />
                <Line dataKey="full" name="Full Hybrid Model" stroke="#6366F1" strokeWidth={2} dot={false} type="monotone" />
                <Line dataKey="mechanistic" name="Mechanistic Only" stroke="#94A3B8" strokeWidth={2} strokeDasharray="5 5" dot={false} type="monotone" />
                <Area dataKey="neural" name="Neural Contribution" fill="#6366F1" fillOpacity={0.15} stroke="#6366F1" strokeWidth={1} strokeDasharray="3 3" type="monotone" />
              </ComposedChart>
            </ResponsiveContainer>
            <p className="text-xs text-muted-foreground mt-2 text-center">
              The shaded area shows where the neural network corrects the mechanistic model. Larger deviations indicate
              complex dynamics (e.g., nonlinear absorption, tissue binding) not captured by classical equations.
            </p>
          </CardContent>
        </Card>
      )}

      {/* Insights */}
      <Card>
        <CardHeader><CardTitle className="text-sm flex items-center gap-2"><Info className="h-4 w-4" /> Key Insights</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {nodeModel?.success && (
            <>
              <div className="flex items-start gap-2">
                <Badge variant="secondary" className="shrink-0 mt-0.5 text-xs">Fit</Badge>
                <p className="text-sm">
                  Neural ODE R² = {nodeModel.metrics.r_squared.toFixed(4)}, RMSE = {nodeModel.metrics.rmse.toFixed(4)}.
                  {nodeModel.metrics.r_squared > 0.95 ? " Excellent fit." : nodeModel.metrics.r_squared > 0.85 ? " Good fit." : " Moderate fit; consider more data or longer training."}
                </p>
              </div>
              {decomp && (
                <div className="flex items-start gap-2">
                  <Badge variant="secondary" className="shrink-0 mt-0.5 text-xs">Decomp</Badge>
                  <p className="text-sm">
                    {Math.max(...decomp.neural_contribution.map(Math.abs)) < 0.5 * Math.max(...decomp.mechanistic.map(Math.abs))
                      ? "The mechanistic component dominates predictions. The neural network provides small corrections, suggesting the classical model captures most dynamics."
                      : "Significant neural corrections detected. The data contains dynamics not fully captured by the classical compartmental model (e.g., nonlinear absorption, complex distribution)."}
                  </p>
                </div>
              )}
            </>
          )}
          {classicalModels.length > 0 && (
            <div className="flex items-start gap-2">
              <Badge variant="secondary" className="shrink-0 mt-0.5 text-xs">Compare</Badge>
              <p className="text-sm">
                Best classical: {classicalModels.sort((a, b) => a.metrics.aic - b.metrics.aic)[0].model_name}
                (R² = {classicalModels.sort((a, b) => a.metrics.aic - b.metrics.aic)[0].metrics.r_squared.toFixed(4)}).
                {nodeModel && nodeModel.metrics.aic < classicalModels[0].metrics.aic
                  ? " Neural ODE outperforms classical models by AIC."
                  : " Classical model is preferred by AIC (simpler model with comparable fit)."}
              </p>
            </div>
          )}
          <Separator />
          <p className="text-xs text-muted-foreground">
            This decomposition is key for FDA credibility assessment (Step 4: Model Validation).
            It demonstrates that predictions are traceable to both mechanistic pharmacokinetic knowledge
            and data-driven neural network components.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
