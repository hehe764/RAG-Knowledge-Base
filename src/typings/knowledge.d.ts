declare namespace Knowledge {
  interface DocumentItem {
    id: string
    name: string
    contentType: string
    extension: string
    sizeBytes: number
    status: 'processing' | 'ready' | 'failed'
    chunkCount: number
    errorMessage: string | null
    createdAt: string
    updatedAt: string
  }

  interface DocumentState {
    documents: DocumentItem[]
    loading: boolean
  }
}
