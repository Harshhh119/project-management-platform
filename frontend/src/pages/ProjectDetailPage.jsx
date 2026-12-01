import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Plus, Search, Trash2, UserPlus } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

const STATUSES = ["Todo", "In Progress", "Completed"];
const PRIORITIES = ["Low", "Medium", "High"];

export default function ProjectDetailPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [project, setProject] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [meta, setMeta] = useState({ page: 1, total_pages: 1, total: 0 });
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState({ type: "", text: "" });

  // Filters & search
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [page, setPage] = useState(1);

  // Project edit
  const [editingProject, setEditingProject] = useState(false);
  const [projectForm, setProjectForm] = useState({ name: "", description: "", status: "active" });

  // Member add
  const [userQuery, setUserQuery] = useState("");
  const [userResults, setUserResults] = useState([]);

  // Create task
  const [showNewTask, setShowNewTask] = useState(false);
  const [taskForm, setTaskForm] = useState({
    title: "",
    description: "",
    priority: "Medium",
    due_date: "",
    assignee_id: "",
  });

  // Drag state
  const [draggedTaskId, setDraggedTaskId] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [projRes, tasksRes] = await Promise.all([
        api.getProject(projectId),
        api.listProjectTasks(projectId, {
          search: search.trim() || undefined,
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
          page,
          page_size: 30,
        }),
      ]);
      const p = projRes.data;
      setProject(p);
      setProjectForm({
        name: p.name,
        description: p.description || "",
        status: p.status,
      });
      setTasks(tasksRes.data || []);
      setMeta(tasksRes.meta || { page: 1, total_pages: 1, total: 0 });
    } catch (err) {
      setFeedback({ type: "error", text: err.message || "Failed to load project" });
    } finally {
      setLoading(false);
    }
  }, [projectId, search, statusFilter, priorityFilter, page]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function handleUpdateProject(e) {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    try {
      await api.updateProject(projectId, {
        name: projectForm.name.trim(),
        description: projectForm.description.trim() || null,
        status: projectForm.status,
      });
      setEditingProject(false);
      setFeedback({ type: "success", text: "Project updated." });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleDeleteProject() {
    if (!window.confirm("Delete this project and all its tasks?")) return;
    try {
      await api.deleteProject(projectId);
      navigate("/projects");
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleSearchUsers(q) {
    setUserQuery(q);
    if (!q.trim()) {
      setUserResults([]);
      return;
    }
    try {
      const res = await api.searchUsers(q);
      setUserResults(res.data || []);
    } catch {
      setUserResults([]);
    }
  }

  async function handleAddMember(userId) {
    setFeedback({ type: "", text: "" });
    try {
      await api.addProjectMember(projectId, userId);
      setUserQuery("");
      setUserResults([]);
      setFeedback({ type: "success", text: "Member added to project." });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleRemoveMember(userId) {
    setFeedback({ type: "", text: "" });
    try {
      await api.removeProjectMember(projectId, userId);
      setFeedback({ type: "success", text: "Member removed." });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleCreateTask(e) {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    if (taskForm.title.trim().length < 2) {
      setFeedback({ type: "error", text: "Task title must be at least 2 characters." });
      return;
    }
    try {
      await api.createTask(projectId, {
        title: taskForm.title.trim(),
        description: taskForm.description.trim() || null,
        priority: taskForm.priority,
        due_date: taskForm.due_date ? new Date(taskForm.due_date).toISOString() : null,
        assignee_id: taskForm.assignee_id || null,
      });
      setTaskForm({ title: "", description: "", priority: "Medium", due_date: "", assignee_id: "" });
      setShowNewTask(false);
      setFeedback({ type: "success", text: "Task created." });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleStatusChange(taskId, nextStatus) {
    setFeedback({ type: "", text: "" });
    try {
      await api.updateTask(taskId, { status: nextStatus });
      setFeedback({ type: "success", text: `Task moved to ${nextStatus}.` });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  async function handleDeleteTask(taskId) {
    setFeedback({ type: "", text: "" });
    try {
      await api.deleteTask(taskId);
      setFeedback({ type: "success", text: "Task deleted." });
      await loadData();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  if (loading && !project) {
    return (
      <div className="empty-state">
        <div className="spinner" />
        <p>Loading project...</p>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="card">
        <div className="alert alert-error">{feedback.text || "Project not found."}</div>
        <Link to="/projects" className="btn btn-secondary">
          Back to Projects
        </Link>
      </div>
    );
  }

  const isOwner = project.owner_id === user?.id;

  return (
    <div>
      <div className="page-header">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
            <h1>{project.name}</h1>
            <span className={`badge badge-${project.status}`}>{project.status}</span>
          </div>
          <p className="page-subtitle">{project.description || "No description provided."}</p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primary" onClick={() => setShowNewTask((v) => !v)}>
            <Plus size={16} />
            <span>{showNewTask ? "Close Task Form" : "New Task"}</span>
          </button>
          {isOwner && (
            <>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setEditingProject((v) => !v)}
              >
                Edit Project
              </button>
              <button type="button" className="btn btn-danger" onClick={handleDeleteProject}>
                <Trash2 size={16} />
              </button>
            </>
          )}
        </div>
      </div>

      {feedback.text && (
        <div className={`alert ${feedback.type === "error" ? "alert-error" : "alert-success"}`}>
          <span>{feedback.text}</span>
          <button
            type="button"
            className="btn btn-sm btn-secondary"
            onClick={() => setFeedback({ type: "", text: "" })}
          >
            Dismiss
          </button>
        </div>
      )}

      {editingProject && (
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h2 style={{ marginTop: 0, fontSize: "1.05rem" }}>Update Project</h2>
          <form onSubmit={handleUpdateProject}>
            <div className="form-group">
              <label htmlFor="edit-proj-name">Name</label>
              <input
                id="edit-proj-name"
                className="input"
                value={projectForm.name}
                onChange={(e) => setProjectForm({ ...projectForm, name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label htmlFor="edit-proj-desc">Description</label>
              <textarea
                id="edit-proj-desc"
                className="textarea"
                rows={2}
                value={projectForm.description}
                onChange={(e) => setProjectForm({ ...projectForm, description: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label htmlFor="edit-proj-status">Status</label>
              <select
                id="edit-proj-status"
                className="select"
                value={projectForm.status}
                onChange={(e) => setProjectForm({ ...projectForm, status: e.target.value })}
              >
                <option value="active">active</option>
                <option value="archived">archived</option>
              </select>
            </div>
            <button type="submit" className="btn btn-primary btn-sm">
              Save Changes
            </button>
          </form>
        </div>
      )}

      {showNewTask && (
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h2 style={{ marginTop: 0, fontSize: "1.05rem" }}>Create Task</h2>
          <form onSubmit={handleCreateTask}>
            <div className="form-group">
              <label htmlFor="task-title">Title</label>
              <input
                id="task-title"
                className="input"
                value={taskForm.title}
                onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
                placeholder="e.g. Implement JWT refresh flow"
              />
            </div>
            <div className="form-group">
              <label htmlFor="task-desc">Description</label>
              <textarea
                id="task-desc"
                className="textarea"
                rows={2}
                value={taskForm.description}
                onChange={(e) => setTaskForm({ ...taskForm, description: e.target.value })}
              />
            </div>
            <div className="toolbar">
              <div style={{ flex: 1, minWidth: 150 }}>
                <label htmlFor="task-prio" style={{ fontSize: "0.85rem", fontWeight: 500 }}>
                  Priority
                </label>
                <select
                  id="task-prio"
                  className="select"
                  value={taskForm.priority}
                  onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}
                >
                  {PRIORITIES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>
              <div style={{ flex: 1, minWidth: 160 }}>
                <label htmlFor="task-due" style={{ fontSize: "0.85rem", fontWeight: 500 }}>
                  Due Date
                </label>
                <input
                  id="task-due"
                  type="datetime-local"
                  className="input"
                  value={taskForm.due_date}
                  onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })}
                />
              </div>
              <div style={{ flex: 1, minWidth: 180 }}>
                <label htmlFor="task-assignee" style={{ fontSize: "0.85rem", fontWeight: 500 }}>
                  Assignee
                </label>
                <select
                  id="task-assignee"
                  className="select"
                  value={taskForm.assignee_id}
                  onChange={(e) => setTaskForm({ ...taskForm, assignee_id: e.target.value })}
                >
                  <option value="">Unassigned</option>
                  {project.members?.map((m) => (
                    <option key={m.user_id} value={m.user_id}>
                      {m.user?.full_name || m.user_id}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <button type="submit" className="btn btn-primary btn-sm">
              Create Task
            </button>
          </form>
        </div>
      )}

      {/* Members Panel */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h2 style={{ marginTop: 0, fontSize: "1.05rem" }}>
          Project Members ({project.members?.length || 0})
        </h2>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: isOwner ? "1rem" : 0 }}>
          {project.members?.map((m) => (
            <div
              key={m.id}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.4rem",
                background: "var(--surface-muted)",
                padding: "0.3rem 0.65rem",
                borderRadius: 999,
                fontSize: "0.85rem",
              }}
            >
              <span>
                {m.user?.full_name || m.user_id}
                {m.user_id === project.owner_id ? " (Owner)" : ""}
              </span>
              {isOwner && m.user_id !== project.owner_id && (
                <button
                  type="button"
                  onClick={() => handleRemoveMember(m.user_id)}
                  style={{ border: "none", background: "transparent", color: "var(--danger)", padding: 0 }}
                  title="Remove member"
                >
                  ×
                </button>
              )}
            </div>
          ))}
        </div>

        {isOwner && (
          <div style={{ position: "relative", maxWidth: 360 }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <UserPlus size={16} color="var(--text-muted)" />
              <input
                className="input"
                placeholder="Search users by name or email to add..."
                value={userQuery}
                onChange={(e) => handleSearchUsers(e.target.value)}
              />
            </div>
            {userResults.length > 0 && (
              <div
                className="card"
                style={{
                  position: "absolute",
                  top: "100%",
                  left: 0,
                  right: 0,
                  zIndex: 10,
                  marginTop: "0.25rem",
                  padding: "0.5rem",
                }}
              >
                {userResults.map((u) => (
                  <button
                    key={u.id}
                    type="button"
                    className="btn btn-secondary btn-sm"
                    style={{ width: "100%", justifyContent: "space-between", marginBottom: "0.25rem" }}
                    onClick={() => handleAddMember(u.id)}
                  >
                    <span>
                      {u.full_name} (@{u.username})
                    </span>
                    <span>Add</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Task Search & Filters */}
      <div className="toolbar">
        <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
          <Search
            size={16}
            style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
          />
          <input
            className="input"
            style={{ paddingLeft: "2rem" }}
            placeholder="Search tasks by title or description..."
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
          />
        </div>
        <select
          className="select"
          style={{ width: 160 }}
          value={statusFilter}
          onChange={(e) => {
            setPage(1);
            setStatusFilter(e.target.value);
          }}
        >
          <option value="">All Statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          className="select"
          style={{ width: 160 }}
          value={priorityFilter}
          onChange={(e) => {
            setPage(1);
            setPriorityFilter(e.target.value);
          }}
        >
          <option value="">All Priorities</option>
          {PRIORITIES.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </div>

      {/* Kanban Board (Drag-and-Drop + Dropdown Status Control) */}
      <div className="kanban-board">
        {STATUSES.map((colStatus) => {
          const colTasks = tasks.filter((t) => t.status === colStatus);
          return (
            <div
              key={colStatus}
              className="kanban-column"
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => {
                if (draggedTaskId) {
                  handleStatusChange(draggedTaskId, colStatus);
                  setDraggedTaskId(null);
                }
              }}
            >
              <div className="kanban-column-header">
                <span>{colStatus}</span>
                <span className={`badge badge-${colStatus}`}>{colTasks.length}</span>
              </div>

              {colTasks.length === 0 ? (
                <div className="empty-state" style={{ padding: "1.5rem 0.5rem", fontSize: "0.85rem" }}>
                  No {colStatus} tasks
                </div>
              ) : (
                colTasks.map((task) => (
                  <div
                    key={task.id}
                    className="task-card"
                    draggable
                    onDragStart={() => setDraggedTaskId(task.id)}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                      <Link to={`/tasks/${task.id}`} style={{ fontWeight: 600, color: "var(--text)" }}>
                        {task.title}
                      </Link>
                      <span className={`badge badge-${task.priority}`}>{task.priority}</span>
                    </div>
                    {task.description && (
                      <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", margin: "0.4rem 0" }}>
                        {task.description.slice(0, 90)}
                        {task.description.length > 90 ? "..." : ""}
                      </p>
                    )}
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        marginTop: "0.65rem",
                        gap: "0.5rem",
                      }}
                    >
                      <select
                        aria-label={`Change status for ${task.title}`}
                        className="select"
                        style={{ padding: "0.25rem 0.45rem", fontSize: "0.78rem", width: "auto" }}
                        value={task.status}
                        onChange={(e) => handleStatusChange(task.id, e.target.value)}
                      >
                        {STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>

                      {isOwner && task.status === "Todo" && (
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDeleteTask(task.id)}
                          title="Delete Todo task"
                        >
                          <Trash2 size={13} />
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          );
        })}
      </div>

      {meta.total_pages > 1 && (
        <div className="toolbar" style={{ justifyContent: "center", marginTop: "1.5rem" }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
          >
            Previous
          </button>
          <span style={{ fontSize: "0.875rem", color: "var(--text-muted)" }}>
            Page {page} of {meta.total_pages}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={page >= meta.total_pages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
