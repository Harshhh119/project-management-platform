import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Trash2 } from "lucide-react";
import { api } from "../api/client";

export default function TaskDetailPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();

  const [task, setTask] = useState(null);
  const [members, setMembers] = useState([]);
  const [form, setForm] = useState({
    title: "",
    description: "",
    status: "Todo",
    priority: "Medium",
    due_date: "",
    assignee_id: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState({ type: "", text: "" });

  useEffect(() => {
    api
      .getTask(taskId)
      .then(async (res) => {
        const t = res.data;
        setTask(t);
        setForm({
          title: t.title,
          description: t.description || "",
          status: t.status,
          priority: t.priority,
          due_date: t.due_date ? t.due_date.slice(0, 16) : "",
          assignee_id: t.assignee_id || "",
        });
        const projRes = await api.getProject(t.project_id);
        setMembers(projRes.data?.members || []);
      })
      .catch((err) => setFeedback({ type: "error", text: err.message || "Failed to load task" }))
      .finally(() => setLoading(false));
  }, [taskId]);

  async function handleSave(e) {
    e.preventDefault();
    setFeedback({ type: "", text: "" });
    setSaving(true);
    try {
      const res = await api.updateTask(taskId, {
        title: form.title.trim(),
        description: form.description.trim() || null,
        status: form.status,
        priority: form.priority,
        due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
        assignee_id: form.assignee_id || null,
      });
      setTask(res.data);
      setFeedback({ type: "success", text: "Task updated successfully." });
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!window.confirm("Delete this task?")) return;
    setFeedback({ type: "", text: "" });
    try {
      await api.deleteTask(taskId);
      navigate(`/projects/${task.project_id}`);
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  }

  if (loading) {
    return (
      <div className="empty-state">
        <div className="spinner" />
        <p>Loading task details...</p>
      </div>
    );
  }

  if (!task) {
    return (
      <div className="card">
        <div className="alert alert-error">{feedback.text || "Task not found."}</div>
        <Link to="/projects" className="btn btn-secondary">
          Back to Projects
        </Link>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 760 }}>
      <div className="page-header">
        <div>
          <Link
            to={`/projects/${task.project_id}`}
            style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem", fontSize: "0.9rem", marginBottom: "0.4rem" }}
          >
            <ArrowLeft size={15} />
            <span>Back to Project Board</span>
          </Link>
          <h1>{task.title}</h1>
        </div>
        <button type="button" className="btn btn-danger" onClick={handleDelete}>
          <Trash2 size={16} />
          <span>Delete</span>
        </button>
      </div>

      {feedback.text && (
        <div className={`alert ${feedback.type === "error" ? "alert-error" : "alert-success"}`}>
          <span>{feedback.text}</span>
        </div>
      )}

      <div className="card">
        <form onSubmit={handleSave}>
          <div className="form-group">
            <label htmlFor="td-title">Title</label>
            <input
              id="td-title"
              className="input"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label htmlFor="td-desc">Description</label>
            <textarea
              id="td-desc"
              className="textarea"
              rows={4}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>

          <div className="toolbar">
            <div className="form-group" style={{ flex: 1, minWidth: 160 }}>
              <label htmlFor="td-status">Status</label>
              <select
                id="td-status"
                className="select"
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                <option value="Todo">Todo</option>
                <option value="In Progress">In Progress</option>
                <option value="Completed">Completed</option>
              </select>
            </div>

            <div className="form-group" style={{ flex: 1, minWidth: 160 }}>
              <label htmlFor="td-prio">Priority</label>
              <select
                id="td-prio"
                className="select"
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
              </select>
            </div>
          </div>

          <div className="toolbar">
            <div className="form-group" style={{ flex: 1, minWidth: 200 }}>
              <label htmlFor="td-due">Due Date</label>
              <input
                id="td-due"
                type="datetime-local"
                className="input"
                value={form.due_date}
                onChange={(e) => setForm({ ...form, due_date: e.target.value })}
              />
            </div>

            <div className="form-group" style={{ flex: 1, minWidth: 200 }}>
              <label htmlFor="td-assignee">Assignee</label>
              <select
                id="td-assignee"
                className="select"
                value={form.assignee_id}
                onChange={(e) => setForm({ ...form, assignee_id: e.target.value })}
              >
                <option value="">Unassigned</option>
                {members.map((m) => (
                  <option key={m.user_id} value={m.user_id}>
                    {m.user?.full_name || m.user_id}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.5rem" }}>
            <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
              Created: {new Date(task.created_at).toLocaleString()}
              {task.completed_at ? ` • Completed: ${new Date(task.completed_at).toLocaleString()}` : ""}
            </span>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? <span className="spinner" /> : "Save Task"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
