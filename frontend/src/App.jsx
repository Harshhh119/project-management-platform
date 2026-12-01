export default function App() {
  const apiUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 720, margin: "4rem auto", padding: "0 1rem" }}>
      <h1>TaskFlow Project Management Platform</h1>
      <p>
        Backend API &amp; MySQL Database Design phase is active. Interactive API docs are available at{" "}
        <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
          Swagger UI
        </a>
        .
      </p>
      <p>
        Configured API Base URL: <code>{apiUrl}</code>
      </p>
    </main>
  );
}
