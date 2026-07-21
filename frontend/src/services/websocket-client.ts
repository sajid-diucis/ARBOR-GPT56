export type WebSocketClientOptions = Readonly<{ url: string }>

export class WebSocketClient {
  public readonly options: WebSocketClientOptions

  constructor(options: WebSocketClientOptions) {
    this.options = options
  }
}
