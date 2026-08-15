import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import FormInput from "./FormInput";

describe("FormInput", () => {
  it("renders the label", () => {
    render(<FormInput label="Email" />);
    expect(screen.getByText("Email")).toBeInTheDocument();
  });

  it("forwards typed input to onChange", async () => {
    const handleChange = vi.fn();
    const { container } = render(<FormInput label="Email" onChange={handleChange} />);

    const input = container.querySelector("input");
    await userEvent.type(input, "hi");
    expect(handleChange).toHaveBeenCalled();
  });

  it("shows an error message when provided", () => {
    render(<FormInput label="Email" error="Email is required" />);
    expect(screen.getByText("Email is required")).toBeInTheDocument();
  });
});
