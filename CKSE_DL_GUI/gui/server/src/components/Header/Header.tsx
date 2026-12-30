import { useEffect, useState } from "react";
import "./Header.css";

function Header() {
  const [title, setTitle] = useState<string>("Cloud Server");
  const [devices, setDevices] = useState<number[]>([]);

  useEffect(() => {
    window.setHeader = (title: string) => {
      setTitle(title);
    };

    window.setDevices = (ports: number[]) => {
      setDevices(ports);
    };
  }, []);

  return (
    <div className="header">
      <h1 className="logo">{title}</h1>
      <div className="devices">
        <span className={devices.length > 0 ? "dot online" : "dot"}></span>
        {devices.length > 0 ? (
          <>
            <span>{devices.length} 台裝置連線中</span>
            {devices.map((port) => (
              <span key={port} className="port">
                {port}
              </span>
            ))}
          </>
        ) : (
          <span>等待裝置連線</span>
        )}
      </div>
    </div>
  );
}

export default Header;
