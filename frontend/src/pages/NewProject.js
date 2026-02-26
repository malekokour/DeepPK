import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Layout from "@/components/Layout";
import api from "@/lib/api";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Upload, Database, ArrowRight, FileSpreadsheet } from "lucide-react";
import { toast } from "sonner";

export default function NewProject() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [dataSource, setDataSource] = useState("sample");
  const [sampleDataset, setSampleDataset] = useState("");
  const [csvFile, setCsvFile] = useState(null);
  const [sampleDatasets, setSampleDatasets] = useState([]);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    api.get("/sample-datasets").then((res) => setSampleDatasets(res.data)).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim()) {
      toast.error("Project name is required");
      return;
    }
    if (dataSource === "sample" && !sampleDataset) {
      toast.error("Select a sample dataset");
      return;
    }
    if (dataSource === "upload" && !csvFile) {
      toast.error("Upload a CSV file");
      return;
    }

    setCreating(true);
    try {
      const projectRes = await api.post("/projects", { name: name.trim(), description: description.trim() });
      const projectId = projectRes.data.id;

      if (dataSource === "sample") {
        await api.post(`/projects/${projectId}/sample-data`, { dataset_name: sampleDataset });
      } else {
        const formData = new FormData();
        formData.append("file", csvFile);
        await api.post(`/projects/${projectId}/upload`, formData, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }

      toast.success("Project created successfully");
      navigate(`/projects/${projectId}`);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to create project");
    } finally {
      setCreating(false);
    }
  };

  return (
    <Layout title="New Project">
      <div className="max-w-2xl mx-auto animate-fade-in">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight">New Project</h1>
          <p className="text-muted-foreground mt-1 text-sm">
            Create a new PK modeling project with your data or a sample dataset.
          </p>
        </div>

        <form onSubmit={handleSubmit} data-testid="new-project-form">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Project Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="project-name">Project Name</Label>
                <Input
                  id="project-name"
                  data-testid="project-name-input"
                  placeholder="e.g., Theophylline PK Analysis"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="project-desc">Description (optional)</Label>
                <Input
                  id="project-desc"
                  data-testid="project-description-input"
                  placeholder="Brief description of the analysis"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="mt-4">
            <CardHeader>
              <CardTitle className="text-lg">Data Source</CardTitle>
              <CardDescription>Choose a sample dataset or upload your own CSV file.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-3 mb-4">
                <button
                  type="button"
                  data-testid="source-sample-button"
                  onClick={() => setDataSource("sample")}
                  className={`flex items-center gap-3 p-4 rounded-lg border text-left transition-all ${
                    dataSource === "sample"
                      ? "border-primary bg-primary/5 ring-1 ring-primary"
                      : "border-border hover:border-primary/30"
                  }`}
                >
                  <Database className="h-5 w-5 text-primary shrink-0" />
                  <div>
                    <p className="text-sm font-medium">Sample Dataset</p>
                    <p className="text-xs text-muted-foreground">Use built-in PK data</p>
                  </div>
                </button>
                <button
                  type="button"
                  data-testid="source-upload-button"
                  onClick={() => setDataSource("upload")}
                  className={`flex items-center gap-3 p-4 rounded-lg border text-left transition-all ${
                    dataSource === "upload"
                      ? "border-primary bg-primary/5 ring-1 ring-primary"
                      : "border-border hover:border-primary/30"
                  }`}
                >
                  <Upload className="h-5 w-5 text-primary shrink-0" />
                  <div>
                    <p className="text-sm font-medium">Upload CSV</p>
                    <p className="text-xs text-muted-foreground">Your own PK data</p>
                  </div>
                </button>
              </div>

              <Separator className="my-4" />

              {dataSource === "sample" ? (
                <div className="space-y-3">
                  <Label>Select Dataset</Label>
                  <Select value={sampleDataset} onValueChange={setSampleDataset} data-testid="sample-dataset-select">
                    <SelectTrigger data-testid="sample-dataset-trigger">
                      <SelectValue placeholder="Choose a dataset..." />
                    </SelectTrigger>
                    <SelectContent>
                      {sampleDatasets.map((ds) => (
                        <SelectItem key={ds.key} value={ds.key} data-testid={`dataset-option-${ds.key}`}>
                          {ds.name} ({ds.n_points} pts, {ds.route.toUpperCase()})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {sampleDataset && sampleDatasets.find((d) => d.key === sampleDataset) && (
                    <p className="text-xs text-muted-foreground">
                      {sampleDatasets.find((d) => d.key === sampleDataset)?.description}
                    </p>
                  )}
                </div>
              ) : (
                <div className="space-y-3">
                  <Label>Upload CSV File</Label>
                  <div
                    className="border-2 border-dashed rounded-lg p-8 text-center cursor-pointer hover:border-primary/50 transition-colors"
                    onClick={() => document.getElementById("csv-upload").click()}
                    data-testid="csv-upload-area"
                  >
                    <FileSpreadsheet className="h-8 w-8 mx-auto text-muted-foreground mb-3" />
                    {csvFile ? (
                      <p className="text-sm font-medium">{csvFile.name}</p>
                    ) : (
                      <>
                        <p className="text-sm font-medium mb-1">Click to upload CSV</p>
                        <p className="text-xs text-muted-foreground">
                          Must contain 'time' and 'concentration' columns
                        </p>
                      </>
                    )}
                  </div>
                  <input
                    id="csv-upload"
                    type="file"
                    accept=".csv"
                    className="hidden"
                    data-testid="csv-file-input"
                    onChange={(e) => setCsvFile(e.target.files[0] || null)}
                  />
                </div>
              )}
            </CardContent>
          </Card>

          <div className="flex justify-end mt-6">
            <Button
              type="button"
              variant="ghost"
              onClick={() => navigate("/")}
              className="mr-3"
              data-testid="cancel-button"
            >
              Cancel
            </Button>
            <Button type="submit" disabled={creating} data-testid="create-project-submit">
              {creating ? "Creating..." : "Create Project"}
              {!creating && <ArrowRight className="ml-2 h-4 w-4" />}
            </Button>
          </div>
        </form>
      </div>
    </Layout>
  );
}
