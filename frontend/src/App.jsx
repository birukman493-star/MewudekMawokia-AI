
import { useEffect, useState } from "react";
import { checkBackend } from "./services/api";

function App() {
  const [status, setStatus] = useState("Checking backend...");

  useEffect(() => {
    checkBackend()
      .then((data) => setStatus(data.status))
      .catch(() => setStatus("Backend connection failed"));
  }, []);

  return (
    <div>
      <h1>GenHack</h1>
      <h2>Backend Status: {status}</h2>
    </div>
  );
}

export default App;
