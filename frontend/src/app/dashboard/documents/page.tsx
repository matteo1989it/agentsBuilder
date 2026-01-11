'use client'

import { useState } from 'react'
import { Upload, FileText, Trash2, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import type { Document } from '@/types'

// Mock data
const mockDocuments: Document[] = []

export default function DocumentsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [documents] = useState<Document[]>(mockDocuments)

  const filteredDocuments = documents.filter((doc) =>
    doc.filename.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Documents</h1>
          <p className="text-muted-foreground mt-2">
            Manage knowledge base documents for your agents
          </p>
        </div>
        <Button>
          <Upload className="h-4 w-4 mr-2" />
          Upload Document
        </Button>
      </div>

      {/* Search */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search documents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Documents Grid */}
      {filteredDocuments.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <FileText className="h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No documents yet</h3>
            <p className="text-sm text-muted-foreground mb-6 text-center max-w-md">
              Upload documents to provide additional knowledge to your agents.
              Supported formats: PDF, DOCX, TXT
            </p>
            <Button>
              <Upload className="h-4 w-4 mr-2" />
              Upload Your First Document
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredDocuments.map((doc) => (
            <DocumentCard key={doc._id} document={doc} />
          ))}
        </div>
      )}

      {/* Upload Instructions */}
      <Card>
        <CardHeader>
          <CardTitle>Upload Instructions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <h4 className="font-medium mb-2">Supported File Types:</h4>
            <div className="flex gap-2">
              <Badge variant="outline">PDF</Badge>
              <Badge variant="outline">DOCX</Badge>
              <Badge variant="outline">TXT</Badge>
            </div>
          </div>
          <div>
            <h4 className="font-medium mb-2">File Size Limit:</h4>
            <p className="text-sm text-muted-foreground">
              Maximum 50 MB per file
            </p>
          </div>
          <div>
            <h4 className="font-medium mb-2">How it works:</h4>
            <ol className="text-sm text-muted-foreground space-y-1 list-decimal list-inside">
              <li>Upload documents to the platform</li>
              <li>Assign documents to specific agents</li>
              <li>Documents are embedded and indexed automatically</li>
              <li>Agents use RAG to retrieve relevant information</li>
            </ol>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function DocumentCard({ document }: { document: Document }) {
  const getFileIcon = (type: string) => {
    return <FileText className="h-5 w-5" />
  }

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-3">
        <div className="flex items-start gap-3 flex-1">
          <div className="text-muted-foreground">
            {getFileIcon(document.file_type)}
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-medium truncate">{document.filename}</h3>
            <p className="text-xs text-muted-foreground mt-1">
              {formatFileSize(document.size_bytes)}
            </p>
          </div>
        </div>
        <Button variant="ghost" size="icon" className="h-8 w-8">
          <Trash2 className="h-4 w-4 text-destructive" />
        </Button>
      </CardHeader>
      <CardContent>
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <Badge variant="secondary" className="text-xs">
            {document.file_type.toUpperCase()}
          </Badge>
          <span>
            {new Date(document.uploaded_at).toLocaleDateString()}
          </span>
        </div>
      </CardContent>
    </Card>
  )
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
