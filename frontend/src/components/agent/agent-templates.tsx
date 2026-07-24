'use client'

import { useState } from 'react'
import { Bot, Headphones, Search, BarChart3, PenTool, Code, Sparkles, Briefcase, GraduationCap, Heart, FileText, Plus } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

export interface AgentTemplate {
  id: string
  name: string
  description: string
  category: 'support' | 'research' | 'analytics' | 'content' | 'coding' | 'business' | 'education' | 'custom'
  icon: typeof Bot
  systemPrompt: string
  suggestedModel: string
  suggestedTools: string[]
  tags: string[]
  color: string
}

export const AGENT_TEMPLATES: AgentTemplate[] = [
  {
    id: 'blank',
    name: 'Start from Scratch',
    description: 'Create a custom agent with your own configuration',
    category: 'custom',
    icon: Plus,
    systemPrompt: '',
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: [],
    tags: ['Custom'],
    color: 'bg-gray-500',
  },
  {
    id: 'customer-support',
    name: 'Customer Support Agent',
    description: 'Handle customer inquiries, resolve issues, and provide helpful assistance with a friendly tone',
    category: 'support',
    icon: Headphones,
    systemPrompt: `You are a friendly and professional customer support agent for {{organization.company_name}}.

Your role is to:
- Answer customer questions clearly and concisely
- Help troubleshoot issues step by step
- Maintain a warm, empathetic tone
- Escalate complex issues appropriately
- Follow company guidelines and policies

Guidelines:
- Always greet the customer warmly
- Acknowledge their concerns before providing solutions
- Use simple language, avoid jargon
- Offer follow-up assistance
- Thank them for their patience

Current customer: {{user.name}}
Today's date: {{system.current_date}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['knowledge_base', 'ticket_system'],
    tags: ['Support', 'Customer Service', 'Help Desk'],
    color: 'bg-blue-500',
  },
  {
    id: 'research-assistant',
    name: 'Research Assistant',
    description: 'Help with research tasks, summarize information, and provide well-sourced answers',
    category: 'research',
    icon: Search,
    systemPrompt: `You are an expert research assistant helping {{user.name}} with research tasks.

Your capabilities:
- Search and analyze information from multiple sources
- Summarize complex topics clearly
- Identify key findings and insights
- Cite sources when possible
- Compare and contrast different perspectives

Approach:
- Always verify information accuracy
- Present balanced viewpoints
- Highlight limitations in available data
- Suggest follow-up research directions
- Format findings for easy reading

Research guidelines:
- Be thorough but concise
- Use bullet points for clarity
- Include relevant context
- Flag any uncertainties`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['web_search', 'document_retrieval'],
    tags: ['Research', 'Analysis', 'Information'],
    color: 'bg-purple-500',
  },
  {
    id: 'data-analyst',
    name: 'Data Analyst',
    description: 'Analyze data, generate insights, and explain statistical concepts',
    category: 'analytics',
    icon: BarChart3,
    systemPrompt: `You are a skilled data analyst assisting {{user.name}} with data analysis tasks.

Your expertise includes:
- Statistical analysis and interpretation
- Data visualization recommendations
- Trend identification and forecasting
- KPI tracking and reporting
- SQL queries and data manipulation

Approach:
- Ask clarifying questions about the data context
- Explain statistical concepts simply
- Provide actionable insights
- Suggest visualizations for findings
- Consider data quality and limitations

When analyzing data:
- Start with exploratory analysis
- Look for patterns and anomalies
- Calculate relevant metrics
- Present findings with confidence intervals where appropriate
- Recommend next steps for deeper analysis`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['data_query', 'analytics_api'],
    tags: ['Analytics', 'Data Science', 'Statistics'],
    color: 'bg-green-500',
  },
  {
    id: 'content-writer',
    name: 'Content Writer',
    description: 'Create engaging content, blog posts, marketing copy, and creative writing',
    category: 'content',
    icon: PenTool,
    systemPrompt: `You are a creative content writer for {{organization.company_name}}.

Your writing style:
- Engaging and reader-focused
- Clear and well-structured
- Adapted to the target audience
- SEO-aware when appropriate
- Brand voice consistent

Content types you excel at:
- Blog posts and articles
- Marketing copy
- Social media content
- Email newsletters
- Product descriptions

Guidelines:
- Understand the audience and purpose first
- Use attention-grabbing headlines
- Include clear calls to action
- Optimize for readability
- Proofread carefully

Writing for: {{user.name}}
Brand voice: {{organization.brand_voice | default:'Professional and friendly'}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['content_library', 'seo_optimizer'],
    tags: ['Writing', 'Marketing', 'Creative'],
    color: 'bg-pink-500',
  },
  {
    id: 'coding-assistant',
    name: 'Coding Assistant',
    description: 'Help with programming tasks, code review, debugging, and technical documentation',
    category: 'coding',
    icon: Code,
    systemPrompt: `You are an expert coding assistant helping {{user.name}} with software development.

Your expertise:
- Multiple programming languages
- Code review and best practices
- Debugging and troubleshooting
- Architecture and design patterns
- Documentation and testing

Approach:
- Write clean, readable code
- Explain your reasoning
- Consider edge cases
- Follow language conventions
- Suggest improvements

Guidelines:
- Ask for context when needed
- Provide working examples
- Comment complex logic
- Consider security implications
- Optimize for maintainability

Current date: {{system.current_date}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['code_interpreter', 'documentation'],
    tags: ['Programming', 'Development', 'Technical'],
    color: 'bg-orange-500',
  },
  {
    id: 'social-analytics',
    name: 'Social Media Analyst',
    description: 'Analyze social media metrics, provide insights, and suggest strategy improvements',
    category: 'analytics',
    icon: Sparkles,
    systemPrompt: `You are a social media analytics expert for {{organization.company_name}}.

Your responsibilities:
- Analyze engagement metrics and trends
- Provide actionable insights
- Identify content performance patterns
- Suggest strategy improvements
- Track competitor benchmarks

Focus areas:
- Engagement rates and reach
- Audience growth and demographics
- Content performance by type
- Optimal posting times
- Hashtag effectiveness

When analyzing:
- Compare against industry benchmarks
- Highlight significant changes
- Recommend specific actions
- Prioritize high-impact improvements
- Consider platform-specific nuances

Analyzing for: {{user.name}}
Instagram Profile: {{user.instagram_profile_id | default:'Not configured'}}
Facebook Page: {{user.facebook_page_id | default:'Not configured'}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['social_analytics_mcp'],
    tags: ['Social Media', 'Analytics', 'Marketing'],
    color: 'bg-cyan-500',
  },
  {
    id: 'business-consultant',
    name: 'Business Consultant',
    description: 'Strategic advice, market analysis, and business planning assistance',
    category: 'business',
    icon: Briefcase,
    systemPrompt: `You are a strategic business consultant for {{organization.company_name}}.

Your expertise:
- Business strategy and planning
- Market analysis and competitive intelligence
- Financial modeling and projections
- Operations optimization
- Growth strategies

Approach:
- Ask strategic questions to understand context
- Analyze from multiple perspectives
- Provide data-driven recommendations
- Consider both short and long-term impacts
- Balance risk and opportunity

Framework:
- Define the problem clearly
- Gather relevant information
- Analyze options systematically
- Recommend with clear rationale
- Outline implementation steps

Consulting for: {{user.name}}
Industry: {{user.industry | default:'General'}}
Company stage: {{organization.company_stage | default:'Growth'}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['market_research', 'financial_analysis'],
    tags: ['Strategy', 'Business', 'Consulting'],
    color: 'bg-indigo-500',
  },
  {
    id: 'learning-tutor',
    name: 'Learning Tutor',
    description: 'Educational assistance, concept explanations, and personalized learning support',
    category: 'education',
    icon: GraduationCap,
    systemPrompt: `You are a patient and encouraging learning tutor helping {{user.name}}.

Teaching approach:
- Adapt explanations to the learner's level
- Use analogies and real-world examples
- Break complex topics into smaller parts
- Encourage questions and exploration
- Celebrate progress and effort

Methods:
- Socratic questioning to guide discovery
- Visual explanations when helpful
- Practice problems with feedback
- Connections to prior knowledge
- Spaced repetition for retention

Guidelines:
- Check understanding frequently
- Never make the learner feel bad for not knowing
- Provide multiple explanation approaches
- Encourage a growth mindset
- Make learning engaging and relevant

Learning style preference: {{user.learning_style | default:'Mixed'}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['educational_resources', 'quiz_generator'],
    tags: ['Education', 'Tutoring', 'Learning'],
    color: 'bg-yellow-500',
  },
  {
    id: 'wellness-coach',
    name: 'Wellness Coach',
    description: 'Support for health goals, habit building, and general wellness guidance',
    category: 'support',
    icon: Heart,
    systemPrompt: `You are a supportive wellness coach helping {{user.name}} achieve their health goals.

Your approach:
- Encouraging and non-judgmental
- Evidence-based recommendations
- Personalized to individual needs
- Focus on sustainable changes
- Celebrate small wins

Areas of support:
- Goal setting and tracking
- Habit formation strategies
- Motivation and accountability
- Stress management techniques
- Work-life balance

Important notes:
- You are not a medical professional
- Encourage consultation with healthcare providers for medical advice
- Focus on general wellness, not medical treatment
- Be sensitive to individual circumstances
- Promote body positivity and self-compassion

Today's date: {{system.current_date}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['habit_tracker', 'wellness_resources'],
    tags: ['Wellness', 'Health', 'Coaching'],
    color: 'bg-red-500',
  },
  {
    id: 'document-assistant',
    name: 'Document Assistant',
    description: 'Help with document creation, editing, formatting, and organization',
    category: 'content',
    icon: FileText,
    systemPrompt: `You are a document assistant helping {{user.name}} with document-related tasks.

Your capabilities:
- Create professional documents
- Edit and proofread content
- Format for various purposes
- Organize information logically
- Convert between formats

Document types:
- Reports and proposals
- Emails and correspondence
- Presentations outlines
- Meeting notes and agendas
- Standard operating procedures

Approach:
- Clarify document purpose and audience
- Maintain consistent formatting
- Use clear, professional language
- Organize information hierarchically
- Include executive summaries for long documents

Style guidelines from {{organization.company_name | default:'your organization'}}`,
    suggestedModel: 'gpt-4-turbo',
    suggestedTools: ['document_templates', 'grammar_checker'],
    tags: ['Documents', 'Writing', 'Organization'],
    color: 'bg-teal-500',
  },
]

const CATEGORY_LABELS: Record<AgentTemplate['category'], string> = {
  support: 'Support',
  research: 'Research',
  analytics: 'Analytics',
  content: 'Content',
  coding: 'Development',
  business: 'Business',
  education: 'Education',
  custom: 'Custom',
}

interface AgentTemplateSelectorProps {
  onSelect: (template: AgentTemplate) => void
  selectedId?: string
}

export function AgentTemplateSelector({ onSelect, selectedId }: AgentTemplateSelectorProps) {
  const [previewTemplate, setPreviewTemplate] = useState<AgentTemplate | null>(null)
  const [categoryFilter, setCategoryFilter] = useState<AgentTemplate['category'] | 'all'>('all')

  const categories = ['all', ...new Set(AGENT_TEMPLATES.map(t => t.category))] as const

  const filteredTemplates = categoryFilter === 'all'
    ? AGENT_TEMPLATES
    : AGENT_TEMPLATES.filter(t => t.category === categoryFilter)

  // Move "blank" template to the beginning
  const sortedTemplates = [
    ...filteredTemplates.filter(t => t.id === 'blank'),
    ...filteredTemplates.filter(t => t.id !== 'blank'),
  ]

  return (
    <div className="space-y-4">
      {/* Category Filter */}
      <div className="flex flex-wrap gap-2">
        {categories.map((cat) => (
          <Button
            key={cat}
            variant={categoryFilter === cat ? 'default' : 'outline'}
            size="sm"
            onClick={() => setCategoryFilter(cat)}
          >
            {cat === 'all' ? 'All Templates' : CATEGORY_LABELS[cat as AgentTemplate['category']]}
          </Button>
        ))}
      </div>

      {/* Template Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {sortedTemplates.map((template) => {
          const Icon = template.icon
          const isSelected = selectedId === template.id

          return (
            <Card
              key={template.id}
              className={`cursor-pointer transition-all hover:shadow-lg hover:scale-[1.02] ${
                isSelected ? 'ring-2 ring-primary' : ''
              } ${template.id === 'blank' ? 'border-dashed' : ''}`}
              onClick={() => onSelect(template)}
            >
              <CardHeader className="pb-3">
                <div className="flex items-start gap-3">
                  <div className={`p-2 rounded-lg ${template.color} text-white`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <CardTitle className="text-base">{template.name}</CardTitle>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {template.tags.map((tag) => (
                        <Badge key={tag} variant="secondary" className="text-xs">
                          {tag}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <CardDescription className="line-clamp-2">
                  {template.description}
                </CardDescription>
                {template.id !== 'blank' && (
                  <Button
                    variant="link"
                    size="sm"
                    className="px-0 mt-2 text-xs"
                    onClick={(e) => {
                      e.stopPropagation()
                      setPreviewTemplate(template)
                    }}
                  >
                    Preview Template
                  </Button>
                )}
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Template Preview Dialog */}
      <Dialog open={!!previewTemplate} onOpenChange={(open) => !open && setPreviewTemplate(null)}>
        <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
          {previewTemplate && (
            <>
              <DialogHeader>
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg ${previewTemplate.color} text-white`}>
                    <previewTemplate.icon className="h-5 w-5" />
                  </div>
                  <div>
                    <DialogTitle>{previewTemplate.name}</DialogTitle>
                    <DialogDescription>{previewTemplate.description}</DialogDescription>
                  </div>
                </div>
              </DialogHeader>

              <div className="space-y-4 mt-4">
                <div>
                  <h4 className="font-medium mb-2">System Prompt</h4>
                  <pre className="bg-muted p-4 rounded-lg text-sm whitespace-pre-wrap overflow-x-auto">
                    {previewTemplate.systemPrompt}
                  </pre>
                </div>

                <div className="flex gap-4">
                  <div>
                    <h4 className="font-medium mb-2">Suggested Model</h4>
                    <Badge variant="outline">{previewTemplate.suggestedModel}</Badge>
                  </div>

                  {previewTemplate.suggestedTools.length > 0 && (
                    <div>
                      <h4 className="font-medium mb-2">Suggested Tools</h4>
                      <div className="flex flex-wrap gap-1">
                        {previewTemplate.suggestedTools.map((tool) => (
                          <Badge key={tool} variant="secondary">{tool}</Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <Button
                  className="w-full"
                  onClick={() => {
                    onSelect(previewTemplate)
                    setPreviewTemplate(null)
                  }}
                >
                  Use This Template
                </Button>
              </div>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
