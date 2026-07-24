/**
 * Node Configuration Components Index
 *
 * Exports all node configuration components and a helper function
 * to get the appropriate config component for a node type.
 */

export { AgentNodeConfig } from './AgentNodeConfig'
export { IfElseNodeConfig } from './IfElseNodeConfig'
export { MCPNodeConfig } from './MCPNodeConfig'
export { GuardrailsNodeConfig } from './GuardrailsNodeConfig'
export { WhileNodeConfig } from './WhileNodeConfig'
export { GenericNodeConfig } from './GenericNodeConfig'

/**
 * Get the configuration component for a given node type
 */
export function getNodeConfigComponent(nodeType: string) {
  const configMap: Record<string, string> = {
    agent: 'AgentNodeConfig',
    ifelse: 'IfElseNodeConfig',
    mcp: 'MCPNodeConfig',
    guardrails: 'GuardrailsNodeConfig',
    while: 'WhileNodeConfig',
    // Generic configs
    setstate: 'GenericNodeConfig',
    transform: 'GenericNodeConfig',
    filesearch: 'GenericNodeConfig',
    classify: 'GenericNodeConfig',
    userapproval: 'GenericNodeConfig',
    note: 'GenericNodeConfig',
  }

  return configMap[nodeType] || null
}

/**
 * Check if a node type has configuration
 */
export function hasNodeConfig(nodeType: string): boolean {
  return nodeType !== 'start' && nodeType !== 'end'
}
