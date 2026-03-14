import { render, screen } from "@testing-library/react";
import App from "../App";

describe("App", () => {
  it("renders heading", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: /sling configurator/i })).toBeInTheDocument();
  });

  it("uses monospace baseline", () => {
    render(<App />);
    const root = screen.getByTestId("app-root");
    expect(getComputedStyle(root).fontFamily.toLowerCase()).toContain("mono");
  });
});
