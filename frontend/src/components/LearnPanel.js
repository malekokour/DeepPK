import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { BookOpen, FlaskConical, Brain, Shield, BarChart3, ChevronDown, ChevronUp } from "lucide-react";
import { useState } from "react";

const TOPICS = [
  {
    icon: FlaskConical,
    title: "What are Compartmental PK Models?",
    content: [
      "Pharmacokinetic (PK) models describe how drugs move through the body over time. Compartmental models represent the body as one or more 'compartments' (abstract volumes where drug distributes uniformly).",
      "1-Compartment Model: The simplest model. Drug enters and leaves a single well-mixed compartment. Describes drugs that distribute rapidly.",
      "2-Compartment Model: Adds a 'peripheral' compartment for tissues where drug distributes more slowly. Shows a rapid distribution phase followed by slower elimination.",
      "3-Compartment Model: Adds a second peripheral compartment. Used for drugs with very complex distribution (e.g., some antibiotics, anesthetics).",
      "Classical models use analytical equations (exponentials) fitted to observed concentration-time data using nonlinear least squares (curve_fit).",
    ],
  },
  {
    icon: Brain,
    title: "What are Neural ODEs?",
    content: [
      "Neural Ordinary Differential Equations (Neural ODEs) are a class of deep learning models where a neural network parameterizes the derivative (rate of change) of a dynamical system.",
      "Instead of discrete layers, Neural ODEs define a continuous transformation: dy/dt = f_theta(y, t), where f_theta is a neural network.",
      "For PK modeling, this means: dC/dt = NeuralNetwork(C, t) -- the neural network learns how concentration changes over time.",
      "Hybrid Neural ODEs (used in DeepPK): Combine known PK equations (mechanistic skeleton) with neural network augmentation. The skeleton ensures biological plausibility; the network captures unknown dynamics.",
      "Example: dC/dt = [known elimination: -ke*C] + [neural correction: NN(C,t)]. The NN learns whatever the classical model misses.",
      "This approach was pioneered by James Lu at Genentech (2021) and has been shown to outperform both classical models and pure ML approaches for predicting untested dosing regimens.",
    ],
  },
  {
    icon: BarChart3,
    title: "Understanding Model Comparison Metrics",
    content: [
      "AIC (Akaike Information Criterion): Balances model fit against complexity. Lower AIC = better. Penalizes models with more parameters.",
      "BIC (Bayesian Information Criterion): Similar to AIC but with a stronger penalty for complexity. Preferred when sample sizes are large.",
      "RMSE (Root Mean Square Error): Average prediction error in the same units as concentration. Lower = better fit.",
      "R-squared (R²): Proportion of variance explained by the model. Range 0-1, where 1 = perfect fit.",
      "MAE (Mean Absolute Error): Average absolute prediction error. Less sensitive to outliers than RMSE.",
      "Note: Neural ODEs have many more parameters than classical models, so AIC/BIC penalize them heavily. A Neural ODE with better AIC than a classical model indicates genuinely improved dynamics capture.",
    ],
  },
  {
    icon: Shield,
    title: "FDA Credibility Framework for AI/ML",
    content: [
      "In January 2025, the FDA released draft guidance: 'Considerations for the Use of AI to Support Regulatory Decision-Making.'",
      "The guidance introduces a 7-step risk-based credibility assessment framework for AI models used in drug development:",
      "1. Context of Use: What question does the model address?",
      "2. Model Risk: What happens if the model is wrong?",
      "3. Verification: Is the model correctly implemented?",
      "4. Validation: Does it agree with observed data?",
      "5. Applicability: Is it valid for the intended population?",
      "6. Documentation: Is everything properly recorded?",
      "7. Communication: Are results presented clearly?",
      "DeepPK automatically generates a credibility assessment following this framework, mapping each model's diagnostics to the relevant step.",
      "Additionally, ICH M15 (effective July 2026) explicitly includes AI/ML methods under the MIDD umbrella, giving regulatory legitimacy to these approaches.",
    ],
  },
  {
    icon: FlaskConical,
    title: "Visual Predictive Checks (VPC)",
    content: [
      "VPCs are a standard pharmacometric diagnostic. They answer: 'Can the model reproduce the observed data variability?'",
      "How it works: Simulate many (200+) datasets from the fitted model with estimated residual error.",
      "Plot: Overlay observed data points with prediction intervals (typically 50% and 90%) from simulations.",
      "Interpretation: If most observed data falls within the 90% prediction interval, the model adequately describes the data.",
      "VPCs are particularly important for regulatory submissions as they provide a visual assessment of model adequacy that's intuitive for reviewers.",
    ],
  },
  {
    icon: Brain,
    title: "Mechanistic Decomposition (Explainability)",
    content: [
      "A key challenge with neural network models in regulatory settings is the 'black box' problem: regulators need to understand WHY a model makes its predictions.",
      "DeepPK's hybrid approach provides built-in explainability through mechanistic decomposition:",
      "1. The mechanistic component (classical PK equations) captures known dynamics (absorption, distribution, elimination).",
      "2. The neural augmentation captures unknown/complex dynamics that the mechanistic model misses.",
      "3. By comparing predictions with and without the neural component, we can see exactly WHERE and HOW MUCH the neural network contributes.",
      "If the neural contribution is small: the classical model adequately describes the data.",
      "If the neural contribution is large at specific time points: the data contains dynamics not captured by classical models (e.g., nonlinear absorption, enterohepatic recycling, target-mediated disposition).",
      "This transparency directly addresses the FDA's credibility framework steps 3 (Verification) and 7 (Communication).",
    ],
  },
];

function TopicItem({ topic }) {
  const [open, setOpen] = useState(false);
  const Icon = topic.icon;

  return (
    <Card className="transition-all">
      <CardHeader className="cursor-pointer py-3" onClick={() => setOpen(!open)}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Icon className="h-4 w-4 text-primary shrink-0" />
            <CardTitle className="text-sm">{topic.title}</CardTitle>
          </div>
          {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </div>
      </CardHeader>
      {open && (
        <CardContent className="pt-0">
          <Separator className="mb-3" />
          <div className="space-y-2">
            {topic.content.map((p, i) => (
              <p key={i} className="text-sm text-muted-foreground leading-relaxed">{p}</p>
            ))}
          </div>
        </CardContent>
      )}
    </Card>
  );
}

export default function LearnPanel() {
  return (
    <div className="space-y-4 animate-fade-in" data-testid="learn-tab">
      <Card className="border-primary/20 bg-primary/5">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <BookOpen className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div>
              <p className="text-sm font-medium">Learn About Neural ODE PK Modeling</p>
              <p className="text-xs text-muted-foreground mt-1">
                Understanding the science behind DeepPK. Click each topic to expand.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
      <div className="space-y-3">
        {TOPICS.map((t, i) => <TopicItem key={i} topic={t} />)}
      </div>
    </div>
  );
}
