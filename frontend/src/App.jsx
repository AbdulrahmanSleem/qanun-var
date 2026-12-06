import { useEffect, useState } from "react";
import { TOOLS } from "./data.js";
import { Footer } from "./Layout.jsx";
import Home from "./Home.jsx";
import Tool from "./Tool.jsx";
import Contract from "./Contract.jsx";

const currentPath = () => location.hash.slice(1) || "/";

export default function App() {
  const [path, setPath] = useState(currentPath);

  useEffect(() => {
    const onChange = () => {
      setPath(currentPath());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const tool = Object.values(TOOLS).find((t) => t.path === path);
  let page = <Home />;
  if (tool) page = <Tool key={tool.path} tool={tool} />;
  if (path === "/contract") page = <Contract />;

  return (
    <>
      {page}
      <Footer full={path === "/"} />
    </>
  );
}
