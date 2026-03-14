export function LoadingBar() {
  return (
    <div data-testid="thin-loading-bar" className="h-0.5 w-full border border-black border-x-0 border-t-0">
      <div className="h-full w-1/3 animate-[pulse_1.2s_ease-in-out_infinite] bg-black" />
    </div>
  );
}
