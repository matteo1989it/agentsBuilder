'use client'

import { useEffect, useRef } from 'react'
import Editor, { OnMount } from '@monaco-editor/react'
import type * as Monaco from 'monaco-editor'

interface PromptEditorProps {
  value: string
  onChange: (value: string) => void
  height?: string
  readOnly?: boolean
}

export function PromptEditor({
  value,
  onChange,
  height = '400px',
  readOnly = false,
}: PromptEditorProps) {
  const editorRef = useRef<Monaco.editor.IStandaloneCodeEditor | null>(null)

  const handleEditorDidMount: OnMount = (editor, monaco) => {
    editorRef.current = editor

    // Register custom completions for variables
    monaco.languages.registerCompletionItemProvider('plaintext', {
      provideCompletionItems: (model: any, position: any) => {
        const word = model.getWordUntilPosition(position)
        const range = {
          startLineNumber: position.lineNumber,
          endLineNumber: position.lineNumber,
          startColumn: word.startColumn,
          endColumn: word.endColumn,
        }

        const suggestions: Monaco.languages.CompletionItem[] = [
          {
            label: '{{system.current_date}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{system.current_date}}',
            range,
            documentation: 'Current date (YYYY-MM-DD)',
          },
          {
            label: '{{system.current_time}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{system.current_time}}',
            range,
            documentation: 'Current time (HH:MM:SS)',
          },
          {
            label: '{{user.name}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{user.name}}',
            range,
            documentation: 'User name',
          },
          {
            label: '{{user.email}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{user.email}}',
            range,
            documentation: 'User email',
          },
          {
            label: '{{organization.company_name}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{organization.company_name}}',
            range,
            documentation: 'Organization name',
          },
          {
            label: '{{agent.agent_specialty}}',
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: '{{agent.agent_specialty}}',
            range,
            documentation: 'Agent specialty',
          },
        ]

        return { suggestions }
      },
    })
  }

  return (
    <div className="border rounded-md overflow-hidden">
      <Editor
        height={height}
        defaultLanguage="plaintext"
        value={value}
        onChange={(value) => onChange(value || '')}
        onMount={handleEditorDidMount}
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          lineNumbers: 'on',
          rulers: [],
          wordWrap: 'on',
          readOnly,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 2,
          folding: false,
        }}
        theme="vs-light"
      />
    </div>
  )
}
