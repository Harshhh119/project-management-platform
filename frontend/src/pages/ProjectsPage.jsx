import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Users } from "lucide-react";
import { api } from "../api/client";

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [meta, setMeta] = useState({ page: 1, total_pages: 1, total: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState("");
  const [creating, setCreating] = useState(false);

  async function loadProjects(page = 1) {
    setLoading(true);
    setError("");
    try {
      const res = await api.listProjects(page, 12);
      setProjects(res.data || []);
      setMeta(res.meta || { page: 1, total_pages: 1, total: 0 });
    } catch (err) {
      setError(err.message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProjects(1);
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setFormError("");
    if (name.trim().length < 2) {
      setFormError("Project name must be at least 2 characters.");
      return;
    }
    setCreating(true);
    try {
      await api.createProject({
        name: name.trim(),
        description: description.trim() || null,
      });
      setName("");
      setDescription("");
      setShowCreate(false);
      await loadProjects(1);
    } catch (err) {
      setFormError(err.message || "Failed to create project");
    } finally {
      setCreating(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Projects</h1>
          <p className="page-subtitle">{meta.total} accessible project(s)</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setShowCreate((v) => !v)}>
          <Plus size={16} />
          <span>{showCreate ? "Cancel" : "New Project"}</span>
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {showCreate && (
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h2 style={{ marginTop: 0, fontSize: "1.1rem" }}>Create Project</h2>
          {formError && <div className="alert alert-error">{formError}</div>}
          <form onSubmit={handleCreate}>
            <div className="form-group">
              <label htmlFor="proj-name">Project Name</label>
              <input
                id="proj-name"
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Q1 Mobile Redesign"
              />
            </div>
            <div className="form-group">
              <label htmlFor="proj-desc">Description</label>
              <textarea
                id="proj-desc"
                className="textarea"
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Goals, scope, and timeline..."
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={creating}>
              {creating ? <span className="spinner" /> : "Create Project"}
            </button>
          </form>
        </div>
      )}

      {loading ? (
        <div className="empty-state">
          <div className="spinner" />
          <p>Loading projects...</p>
        </div>
      ) : projects.length === 0 ? (
        <div className="card empty-state">
          <p>No projects found. Create a new project to get started.</p>
        </div>
      ) : (
        <>
          <div className="projects-grid">
            {projects.map((project) => (
              <Link
                key={project.id}
                to={`/projects/${project.id}`}
                className="card"
                style={{ color: "inherit", display: "block" }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong>{project.name}</strong>
                  <span className={`badge badge-${project.status}`}>{project.status}</span>
                </div>
                <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", margin: "0.5rem 0 1rem" }}>
                  {project.description || "No description provided."}
                </p>
                <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.82rem", color: "var(--text-muted)" }}>
                  <Users size={14} />
                  <span>{project.members?.length || 0} member(s)</span>
                </div>
              </Link>
            ))}
          </div>

          {meta.total_pages > 1 && (
            <div className="toolbar" style={{ justifyContent: "center", marginTop: "1.5rem" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={meta.page <= 1}
                onClick={() => loadProjects(meta.page - 1)}
              >
                Previous
              </button>
              <span style={{ fontSize: "0.875rem", color: "var(--text-muted)" }}>
                Page {meta.page} of {meta.total_pages}
              </span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={meta.page >= meta.total_pages}
                onClick={() => loadProjects(meta.page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
