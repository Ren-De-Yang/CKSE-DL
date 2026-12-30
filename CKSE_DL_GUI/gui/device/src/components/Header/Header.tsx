import { useEffect, useState } from "react";
import "./Header.css";

function Header() {
  const [ title,  setTitle ] = useState<string>("Device");

  useEffect(() => {
    window.setHeader = (title: string) => {
      setTitle(title);
    }
  })

  return (
    <div className="header">
      <h1 className="logo">{title}</h1>
    </div>
  );
}

export default Header;
