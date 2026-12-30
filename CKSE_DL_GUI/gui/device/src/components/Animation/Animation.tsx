import { useEffect, useState } from "react";
import "./Animation.css";

function Animation() {
  const [showAnimation, setShowAnimation] = useState<boolean>(false);

  useEffect(() => {
    window.showAnimation = () => {
      setShowAnimation(true);
    };

    window.hideAnimation = () => {
      setShowAnimation(false);
    };
  }, []);

  return (
    <div className="animation" style={{ visibility: showAnimation ? "visible" : "hidden" }}>
      <div className="animation-wrapper">
        <span className="dot"></span>
        <span className="dot"></span>
        <span className="dot"></span>
      </div>
    </div>
  );
}

export default Animation;
