interface InputHook {
  start: () => void;
  stop: () => void;
}

export class HookLifecycle {
  private closing = false;
  private started = false;
  private readonly hook: InputHook;
  private readonly log: (event: string) => void;

  constructor(hook: InputHook, log: (event: string) => void) {
    this.hook = hook;
    this.log = log;
  }

  get isClosing(): boolean {
    return this.closing;
  }

  start(): boolean {
    if (this.closing) return false;
    if (!this.started) {
      this.hook.start();
      this.started = true;
      this.log("hook-started");
    }
    return true;
  }

  shutdown(): void {
    if (this.closing) return;
    this.closing = true;
    if (!this.started) return;
    this.log("hook-stop-started");
    try {
      this.hook.stop();
    } catch (error) {
      this.log("hook-stop-failed");
      throw error;
    }
    this.started = false;
    this.log("hook-stopped");
  }
}
