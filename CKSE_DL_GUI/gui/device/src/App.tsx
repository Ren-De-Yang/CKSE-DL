import Header from "./components/Header/Header";
import InputBox from "./components/InputBox/InputBox";
import Animation from "./components/Animation/Animation";
import History from "./components/History/History";
import LocalState from "./components/LocalState/LocalState";
import SystemLog from "./components/SystemLog/SystemLog";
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
        <div className="localstate-container">
          <LocalState />
        </div>

        <div className="history-container">
          <History />
          <Animation />
        </div>

        <div className="inputbox-container">
          <InputBox />
        </div>
      </main>
    </>
  );
}

export default App;
