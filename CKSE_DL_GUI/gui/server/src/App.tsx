import Header from "./components/Header/Header";
import SystemLog from "./components/SystemLog/SystemLog";
import Storage from "./components/Storage/Storage";
import Activity from "./components/Activity/Activity";
import "./App.css";

function App() {
  return (
    <>
      <div className="systemlog-container">
        <SystemLog />
      </div>
      <div className="header-container">
        <Header />
      </div>

      <main>
        <div className="storage-container">
          <Storage />
        </div>
        <div className="activity-container">
          <Activity />
        </div>
      </main>
    </>
  );
}

export default App;
