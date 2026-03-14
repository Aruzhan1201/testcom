import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";

describe("input modes", () => {
  it("switches to free text mode", async () => {
    render(<App />);
    await userEvent.click(screen.getByRole("tab", { name: /free text/i }));
    expect(screen.getByLabelText(/raw customer spec/i)).toBeInTheDocument();
  });
});
