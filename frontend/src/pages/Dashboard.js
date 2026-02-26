import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import Layout from "@/components/Layout";
import api from "@/lib/api";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Plus, FlaskConical, Clock, CheckCircle2, AlertCircle, Loader2, Database } from "lucide-react";
import { toast } from "sonner";

const STATUS_CONFIG = {
  created: { label: "Created", variant: "secondary", icon: Clock },
  data_loaded: { label: "Data Loaded", variant: "secondary", icon: Database },
  fitting: { label: "Fitting", variant: "default", icon: Loader2 },
  completed: { label: "Completed", variant: "default", icon: CheckCircle2 },
  failed: { label: "Failed", variant: "destructive", icon: AlertCircle },
};

function ProjectCard({ project }) {
  const status = STATUS_CONFIG[project.status] || STATUS_CONFIG.created;
  const StatusIcon = status.icon;

  return (
    <Link to={`/projects/${project.id}`} data-testid={`project-card-${project.id}`}>
      <Card className="hover:border-primary/50 transition-all duration-300 cursor-pointer group h-full">
        <CardHeader className="pb-3">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <FlaskConical className="h-4 w-4 text-primary shrink-0" />
              <CardTitle className="text-base line-clamp-1 group-hover:text-primary transition-colors">
                {project.name}
              </CardTitle>
            </div>
            <Badge variant={status.variant} className="shrink-0 text-xs gap-1">
              <StatusIcon className={`h-3 w-3 ${project.status === "fitting" ? "animate-spin" : ""}`} />
              {status.label}
            </Badge>
          </div>
          {project.description && (
            <CardDescription className="line-clamp-2 mt-1">{project.description}</CardDescription>
          )}
        </CardHeader>
        <CardContent className="pt-0">
          <div className="flex items-center gap-4 text-xs text-muted-foreground">
            {project.data_source && (
              <span className="font-mono">{project.data_source}</span>
            )}
            <span>{new Date(project.created_at).toLocaleDateString()}</span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export default function Dashboard() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.get("/projects")
      .then((res) => setProjects(res.data))
      .catch(() => toast.error("Failed to load projects"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout title="Projects">
      <div className="animate-fade-in">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Projects</h1>
            <p className="text-muted-foreground mt-1 text-sm">
              Create and manage your PK modeling projects.
            </p>
          </div>
          <Button onClick={() => navigate("/projects/new")} data-testid="create-project-button">
            <Plus className="mr-2 h-4 w-4" />
            New Project
          </Button>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="p-6"><Skeleton className="h-4 w-3/4 mb-3" /><Skeleton className="h-3 w-1/2" /></Card>
            ))}
          </div>
        ) : projects.length === 0 ? (
          <Card className="border-dashed" data-testid="empty-state">
            <CardContent className="flex flex-col items-center justify-center py-16">
              <FlaskConical className="h-12 w-12 text-muted-foreground/50 mb-4" />
              <h3 className="text-lg font-semibold mb-1">No projects yet</h3>
              <p className="text-muted-foreground text-sm mb-6 text-center max-w-sm">
                Create your first project to start fitting Neural ODE and classical compartmental models to your PK data.
              </p>
              <Button onClick={() => navigate("/projects/new")} data-testid="create-first-project-button">
                <Plus className="mr-2 h-4 w-4" />
                Create First Project
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
