import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { ResponsiveContainer, ComposedChart, Area, Line, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from "recharts";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useState, useEffect } from "react";

const MODEL_COLORS = { "1-Compartment": "#EC4899", "2-Compartment": "#F59E0B", "3-Compartment": "#10B981", "Neural ODE": "#6366F1" };

export default function VPCChart({ project }) {
  const [selectedModel, setSelectedModel] = useState("");
  const results = project?.results;
  const vpc = results?.vpc;
  const modelNames = vpc ? Object.keys(vpc) : [];

  useEffect(() => {
    if (modelNames.length > 0 && !modelNames.includes(selectedModel)) {
      setSelectedModel(modelNames[0]);
    }
  }, [vpc]);

  if (!vpc || modelNames.length === 0) return null;
  const active = selectedModel || modelNames[0];
  const vpcData = vpc[active];
  if (!vpcData) return null;

  const chartData = vpcData.times.map((t, i) => ({
    time: t,
    median: vpcData.median[i],
    ci90_lower: vpcData.ci90_lower[i],
    ci90_upper: vpcData.ci90_upper[i],
    ci50_lower: vpcData.ci50_lower[i],
    ci50_upper: vpcData.ci50_upper[i],
    ci90_range: [vpcData.ci90_lower[i], vpcData.ci90_upper[i]],
    ci50_range: [vpcData.ci50_lower[i], vpcData.ci50_upper[i]],
  }));

  const obsData = results.data.times.map((t, i) => ({ time: t, observed: results.data.concentrations[i] }));
  const color = MODEL_COLORS[selectedModel] || "#6366F1";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm">Visual Predictive Check (VPC)</CardTitle>
          {modelNames.length > 1 && (
            <Select value={selectedModel} onValueChange={setSelectedModel}>
              <SelectTrigger className="w-48" data-testid="vpc-model-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {modelNames.map((n) => <SelectItem key={n} value={n}>{n}</SelectItem>)}
              </SelectContent>
            </Select>
          )}
        </div>
      </CardHeader>
      <CardContent className="chart-container">
        <ResponsiveContainer width="100%" height={380}>
          <ComposedChart data={chartData} margin={{ top: 10, right: 20, bottom: 30, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
            <XAxis dataKey="time" type="number" domain={["dataMin", "dataMax"]}
              label={{ value: "Time (h)", position: "bottom", offset: 10, style: { fontSize: 11 } }} />
            <YAxis label={{ value: "Conc (mg/L)", angle: -90, position: "insideLeft", offset: 10, style: { fontSize: 11 } }} />
            <Tooltip />
            <Legend verticalAlign="top" height={36} />
            <Area dataKey="ci90_upper" stroke="none" fill={color} fillOpacity={0.08} name="90% PI" legendType="none" />
            <Area dataKey="ci90_lower" stroke="none" fill="#fff" fillOpacity={1} legendType="none" />
            <Area dataKey="ci50_upper" stroke="none" fill={color} fillOpacity={0.15} name="50% PI" legendType="none" />
            <Area dataKey="ci50_lower" stroke="none" fill="#fff" fillOpacity={1} legendType="none" />
            <Line dataKey="median" stroke={color} strokeWidth={2} dot={false} name="Median prediction" type="monotone" />
            <Scatter data={obsData} dataKey="observed" name="Observed" fill="hsl(var(--foreground))" r={5} />
          </ComposedChart>
        </ResponsiveContainer>
        <p className="text-xs text-muted-foreground text-center mt-2">
          VPC: 200 simulations with residual error. Shaded bands = 50% and 90% prediction intervals. Observed data points should fall mostly within the bands.
        </p>
      </CardContent>
    </Card>
  );
}
