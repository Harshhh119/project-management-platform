import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, FolderKanban } from "lucide-react";
import { api } from "../api/client";

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [recentProjects, setRecentProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.getDashboardStats(), api.listProjects(1, 5)])
      .then(([statsRes, projectsRes]) => {
        setStats(statsRes.data);
        setRecentProjects(projectsRes.data || []);
      })
      .catch((err) => setError(err.message || "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="empty-state">
        <div className="spinner" />
        <p>Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="page-subtitle">Overview of your projects and task progress</p>
        </div>
        <Link to="/projects" className="btn btn-primary">
          <FolderKanban size={16} />
          <span>View All Projects</span>
        </Link>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {stats && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-label">Total Projects</div>
            <div className="stat-value">{stats.total_projects}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Active Projects</div>
            <div className="stat-value" style={{ color: "var(--primary)" }}>
              {stats.active_projects}
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Total Tasks</div>
            <div className="stat-value">{stats.total_tasks}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Completed Tasks</div>
            <div className="stat-value" style={{ color: "var(--success)" }}>
              {stats.completed_tasks}
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Pending Tasks</div>
            <div className="stat-value" style={{ color: "var(--warning)" }}>
              {stats.pending_tasks}
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="page-header" style={{ marginBottom: "1rem" }}>
          <h2 style={{ margin: 0, fontSize: "1.15rem" }}>Recent Projects</h2>
          <Link to="/projects" style={{ fontSize: "0.9rem" }}>
            Manage projects →
          </Link>
        </div>

        {recentProjects.length === 0 ? (
          <div className="empty-state">
            <p>You are not a member of any projects yet.</p>
            <Link to="/projects" className="btn btn-primary btn-sm">
              Create your first project
            </Link>
          </div>
        ) : (
          <div className="projects-grid">
            {recentProjects.map((project) => (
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
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", color: "var(--primary)" }}>
                  <span>{project.members?.length || 0} member(s)</span>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
                    Open <ArrowRight size={14} />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
