import { defineStore } from 'pinia'
import type { DocumentPayload } from '@/api'
import { fetchDeleteDocument, fetchDocuments, fetchReindexDocument, fetchUploadDocument } from '@/api'

function mapDocument(item: DocumentPayload): Knowledge.DocumentItem {
  return {
    id: item.id,
    name: item.name,
    contentType: item.content_type,
    extension: item.extension,
    sizeBytes: item.size_bytes,
    status: item.status,
    chunkCount: item.chunk_count,
    errorMessage: item.error_message ?? null,
    createdAt: item.created_at,
    updatedAt: item.updated_at,
  }
}

/**
 * 知识库文档状态仓库。
 */
export const useDocumentStore = defineStore('document-store', {
  state: (): Knowledge.DocumentState => ({
    documents: [],
    loading: false,
  }),

  actions: {
    /**
     * 拉取知识库文档列表。
     */
    async fetchDocuments() {
      this.loading = true
      try {
        const { data } = await fetchDocuments()
        this.documents = data.map(mapDocument)
        return this.documents
      }
      finally {
        this.loading = false
      }
    },

    /**
     * 上传文档并刷新列表。
     */
    async uploadDocument(file: File) {
      await fetchUploadDocument(file)
      await this.fetchDocuments()
    },

    /**
     * 删除文档并刷新列表。
     */
    async deleteDocument(documentId: string) {
      await fetchDeleteDocument(documentId)
      await this.fetchDocuments()
    },

    /**
     * 重新索引文档并刷新列表。
     */
    async reindexDocument(documentId: string) {
      await fetchReindexDocument(documentId)
      await this.fetchDocuments()
    },
  },
})
