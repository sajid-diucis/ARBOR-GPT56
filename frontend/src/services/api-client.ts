export type ApiClientOptions = Readonly<{ baseUrl: string }>

export class ApiClient {
  private readonly options: ApiClientOptions

  constructor(options: ApiClientOptions) {
    this.options = options
  }

  public url(path: string): string {
    return new URL(path, this.options.baseUrl).toString()
  }
}
