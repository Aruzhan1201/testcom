import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";

const mockResponse = {
  components: [{ name: "WIRE ROPE LEG", spec: "16 MM", qty: 2 }],
  swl: 0.857,
  spec_label: "WIRE ROPE SLING ASSY | 6x36 | IWRC | 16 MM | EN 13414-1",
  component_svg: "<svg><text>detail</text></svg>",
  assembly_svg: "<svg><text>assembly</text></svg>",
};

describe("generate flow", () => {
  it("posts and renders output", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockResponse,
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    await userEvent.click(screen.getByRole("button", { name: /generate/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(await screen.findByText(/swl:/i)).toBeInTheDocument();
    expect(screen.getByText(/QTY: 2/i)).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});
