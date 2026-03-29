// Bedrock Chat Agent for Real Estate AI Valuation Platform

class BedrockChatAgent {
    constructor() {
        this.isOpen = false;
        this.isMinimized = false;
        this.currentWorkflow = null;
        this.workflowHistory = [];
        this.apiBaseUrl = 'http://localhost:8000/api/v1';
        
        // Initialize chat state
        this.initializeChat();
    }

    initializeChat() {
        // Re-initialize Lucide icons for new elements
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }

    // UI Control Methods
    toggleChat() {
        const chatContainer = document.getElementById('chatContainer');
        const toggleBtn = document.getElementById('chatToggleBtn');
        
        if (chatContainer.style.display === 'none') {
            chatContainer.style.display = 'flex';
            toggleBtn.style.display = 'none';
            this.isOpen = true;
            // Focus input
            setTimeout(() => {
                document.getElementById('chatInput').focus();
            }, 300);
        } else {
            chatContainer.style.display = 'none';
            toggleBtn.style.display = 'flex';
            this.isOpen = false;
        }
    }

    minimizeChat(event) {
        event.stopPropagation();
        const chatContainer = document.getElementById('chatContainer');
        chatContainer.classList.add('minimized');
        this.isMinimized = true;
    }

    closeChat(event) {
        event.stopPropagation();
        const chatContainer = document.getElementById('chatContainer');
        const toggleBtn = document.getElementById('chatToggleBtn');
        
        chatContainer.style.display = 'none';
        toggleBtn.style.display = 'flex';
        this.isOpen = false;
        this.isMinimized = false;
    }

    // Message Handling
    sendMessage() {
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        
        if (!message) return;
        
        // Add user message
        this.addMessage(message, 'user');
        input.value = '';
        
        // Process message
        this.processMessage(message);
    }

    handleChatKeyPress(event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            this.sendMessage();
        }
    }

    addMessage(content, sender = 'bot', type = 'text') {
        const messagesContainer = document.getElementById('chatMessages');
        
        if (type === 'typing') {
            const typingDiv = document.createElement('div');
            typingDiv.className = 'chat-message bot';
            typingDiv.id = 'typing-indicator';
            typingDiv.innerHTML = `
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            `;
            messagesContainer.appendChild(typingDiv);
            this.scrollToBottom();
            return;
        }
        
        // Remove typing indicator if present
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${sender}`;
        
        if (type === 'workflow') {
            messageDiv.innerHTML = `<div class="message-bubble bot">${content}</div>`;
        } else {
            messageDiv.innerHTML = `<div class="message-bubble ${sender}">${content}</div>`;
        }
        
        messagesContainer.appendChild(messageDiv);
        this.scrollToBottom();
    }

    scrollToBottom() {
        const messagesContainer = document.getElementById('chatMessages');
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    // Message Processing and AI Integration
    async processMessage(message) {
        // Show typing indicator
        this.addMessage('', 'bot', 'typing');
        
        try {
            // Check if this is a workflow request
            const workflowType = this.detectWorkflowType(message);
            
            if (workflowType) {
                await this.handleWorkflow(workflowType, message);
            } else {
                // Handle general conversation
                await this.handleGeneralQuery(message);
            }
        } catch (error) {
            console.error('Error processing message:', error);
            this.addMessage('Sorry, I encountered an error while processing your request. Please try again.', 'bot');
        }
    }

    detectWorkflowType(message) {
        const lowerMessage = message.toLowerCase();
        
        // Property valuation workflow
        if (lowerMessage.includes('valuate') || lowerMessage.includes('price') || lowerMessage.includes('worth') || 
            lowerMessage.includes('estimate') || lowerMessage.includes('valuation')) {
            return 'valuation';
        }
        
        // Property analysis workflow
        if (lowerMessage.includes('analyze') || lowerMessage.includes('analysis') || lowerMessage.includes('condition') ||
            lowerMessage.includes('inspect') || lowerMessage.includes('review')) {
            return 'analysis';
        }
        
        // Sales recommendations workflow
        if (lowerMessage.includes('sell') || lowerMessage.includes('sales') || lowerMessage.includes('market') ||
            lowerMessage.includes('recommend') || lowerMessage.includes('strategy')) {
            return 'sales';
        }
        
        // Complete evaluation workflow
        if (lowerMessage.includes('complete') || lowerMessage.includes('full') || lowerMessage.includes('entire') ||
            lowerMessage.includes('everything') || lowerMessage.includes('all steps')) {
            return 'complete';
        }
        
        // Property search
        if (lowerMessage.includes('search') || lowerMessage.includes('find') || lowerMessage.includes('look for')) {
            return 'search';
        }
        
        return null;
    }

    async handleWorkflow(workflowType, message) {
        // Extract property information from message
        const propertyInfo = this.extractPropertyInfo(message);
        
        if (!propertyInfo.address && workflowType !== 'search') {
            this.addMessage('I need a property address to help with that. Could you provide the address of the property you\'d like me to analyze?', 'bot');
            return;
        }
        
        // Start workflow
        this.currentWorkflow = {
            type: workflowType,
            propertyInfo: propertyInfo,
            steps: this.getWorkflowSteps(workflowType),
            currentStep: 0,
            results: {}
        };
        
        this.addMessage(`I'll help you with ${workflowType} for the property at ${propertyInfo.address || 'the specified location'}. Let me start the evaluation process:`, 'bot');
        
        // Show workflow steps
        this.showWorkflowSteps();
        
        // Execute workflow
        await this.executeWorkflow();
    }

    extractPropertyInfo(message) {
        // Simple address extraction - in production, this would be more sophisticated
        const addressPattern = /\d+\s+[^,]+(?:\s+(?:St|Street|Ave|Avenue|Dr|Drive|Ln|Lane|Blvd|Boulevard|Rd|Road|Ct|Court|Pl|Place|Way))/i;
        const match = message.match(addressPattern);
        
        const info = {
            address: match ? match[0] : null,
            message: message
        };
        
        // Extract other details
        if (message.toLowerCase().includes('bedroom') || message.toLowerCase().includes('bed')) {
            const bedMatch = message.match(/(\d+)\s*(?:bed|bedroom|br)/i);
            info.beds = bedMatch ? parseInt(bedMatch[1]) : null;
        }
        
        if (message.toLowerCase().includes('bath') || message.toLowerCase().includes('bathroom')) {
            const bathMatch = message.match(/(\d+(?:\.\d+)?)\s*(?:bath|bathroom|ba)/i);
            info.baths = bathMatch ? parseFloat(bathMatch[1]) : null;
        }
        
        if (message.toLowerCase().includes('sqft') || message.toLowerCase().includes('square')) {
            const sqftMatch = message.match(/(\d+(?:,\d+)*)\s*(?:sqft|square\s*feet)/i);
            info.sqft = sqftMatch ? parseInt(sqftMatch[1].replace(',', '')) : null;
        }
        
        return info;
    }

    getWorkflowSteps(workflowType) {
        const steps = {
            valuation: [
                { name: 'Property Search', description: 'Finding property data from multiple sources' },
                { name: 'Data Collection', description: 'Gathering property details and images' },
                { name: 'Market Analysis', description: 'Analyzing local market conditions' },
                { name: 'Valuation Model', description: 'Running ML valuation models' },
                { name: 'Price Recommendation', description: 'Generating price estimate and range' }
            ],
            analysis: [
                { name: 'Image Analysis', description: 'Analyzing property images with AI' },
                { name: 'Text Analysis', description: 'Processing property descriptions' },
                { name: 'Condition Assessment', description: 'Evaluating property condition' },
                { name: 'Feature Extraction', description: 'Identifying key features and amenities' },
                { name: 'Quality Score', description: 'Calculating overall quality score' }
            ],
            sales: [
                { name: 'Market Positioning', description: 'Analyzing market positioning' },
                { name: 'Competitive Analysis', description: 'Reviewing comparable properties' },
                { name: 'Pricing Strategy', description: 'Developing optimal pricing strategy' },
                { name: 'Sales Recommendations', description: 'Generating sales recommendations' },
                { name: 'Marketing Plan', description: 'Creating marketing strategy' }
            ],
            complete: [
                { name: 'Property Search', description: 'Finding property data from multiple sources' },
                { name: 'Image Analysis', description: 'Analyzing property images with AI' },
                { name: 'Text Analysis', description: 'Processing property descriptions' },
                { name: 'Market Analysis', description: 'Analyzing local market conditions' },
                { name: 'Valuation Model', description: 'Running ML valuation models' },
                { name: 'Sales Strategy', description: 'Developing sales recommendations' },
                { name: 'Marketing Plan', description: 'Creating comprehensive marketing plan' }
            ],
            search: [
                { name: 'Multi-Source Search', description: 'Searching Zillow, Realtor, and Redfin' },
                { name: 'Data Aggregation', description: 'Combining results from all sources' },
                { name: 'Property Matching', description: 'Finding best matches' }
            ]
        };
        
        return steps[workflowType] || steps.valuation;
    }

    showWorkflowSteps() {
        const workflow = this.currentWorkflow;
        let stepsHtml = '<div class="workflow-steps">';
        
        workflow.steps.forEach((step, index) => {
            const status = index < workflow.currentStep ? 'completed' : 
                          index === workflow.currentStep ? 'in-progress' : '';
            
            stepsHtml += `
                <div class="workflow-step ${status}" id="step-${index}">
                    <div class="step-status">
                        <div>
                            <div class="font-medium">${step.name}</div>
                            <div class="text-sm text-gray-600">${step.description}</div>
                        </div>
                        <div class="step-icon ${status}" id="step-icon-${index}">
                            ${index < workflow.currentStep ? '✓' : index === workflow.currentStep ? '⟳' : '○'}
                        </div>
                    </div>
                </div>
            `;
        });
        
        stepsHtml += '</div>';
        
        this.addMessage(stepsHtml, 'bot', 'workflow');
    }

    async executeWorkflow() {
        const workflow = this.currentWorkflow;
        
        for (let i = 0; i < workflow.steps.length; i++) {
            workflow.currentStep = i;
            
            // Update step status
            this.updateStepStatus(i, 'in-progress');
            
            // Execute step
            const result = await this.executeStep(workflow.steps[i], workflow);
            workflow.results[workflow.steps[i].name] = result;
            
            // Update step status to completed
            this.updateStepStatus(i, 'completed');
            
            // Add step result message
            this.addStepResultMessage(workflow.steps[i], result);
            
            // Small delay between steps for better UX
            await new Promise(resolve => setTimeout(resolve, 1000));
        }
        
        // Workflow completed
        this.addWorkflowSummary();
    }

    updateStepStatus(stepIndex, status) {
        const stepElement = document.getElementById(`step-${stepIndex}`);
        const iconElement = document.getElementById(`step-icon-${stepIndex}`);
        
        if (stepElement) {
            stepElement.className = `workflow-step ${status}`;
        }
        
        if (iconElement) {
            iconElement.className = `step-icon ${status}`;
            if (status === 'completed') {
                iconElement.textContent = '✓';
            } else if (status === 'in-progress') {
                iconElement.textContent = '⟳';
            }
        }
    }

    async executeStep(step, workflow) {
        // Simulate API calls to the backend
        const stepName = step.name.toLowerCase().replace(/\s+/g, '_');
        
        try {
            // In a real implementation, these would be actual API calls
            const mockResults = {
                'property_search': { properties: 3, sources: ['Zillow', 'Realtor', 'Redfin'] },
                'data_collection': { images: 12, details: 'Complete', description: 'Gathered all property data' },
                'image_analysis': { condition: 85, quality: 88, features: ['Modern kitchen', 'Hardwood floors'] },
                'text_analysis': { sentiment: 0.7, keywords: ['Spacious', 'Updated', 'Well-maintained'] },
                'market_analysis': { median_price: '$450,000', trend: 'Increasing', days_on_market: 28 },
                'valuation_model': { estimated_value: 475000, confidence: 0.87, range: { low: 455000, high: 495000 } },
                'price_recommendation': { listing_price: 475000, strategy: 'Competitive', days_to_sell: 35 },
                'condition_assessment': { overall_score: 82, issues: ['Minor wear'], upgrades: ['Fresh paint'] },
                'feature_extraction': { beds: 3, baths: 2.5, sqft: 2100, year_built: 2015 },
                'quality_score': { score: 84.5, grade: 'A-', factors: ['Location', 'Condition', 'Amenities'] },
                'market_positioning': { position: 'Above Average', percentile: 75, competition: 'Medium' },
                'competitive_analysis': { comparables: 8, avg_price: 462000, price_difference: '+2.8%' },
                'pricing_strategy': { strategy: 'Value-based', premium: 2.9, urgency: 'Low' },
                'sales_recommendations': { timeline: '6-8 weeks', price_adjustment: 'None', marketing: 'Standard' },
                'marketing_plan': { channels: ['Online', 'Social Media', 'Open House'], budget: '$2,500', roi: '3.2x' },
                'multi-source_search': { total_results: 15, zillow: 6, realtor: 5, redfin: 4 },
                'data_aggregation': { unique_properties: 8, duplicates_removed: 7, merged_data: 'Complete' },
                'property_matching': { best_match: '95%', address_confidence: 'High', data_completeness: '92%' }
            };
            
            // Simulate API delay
            await new Promise(resolve => setTimeout(resolve, 2000));
            
            return mockResults[stepName] || { status: 'completed', message: 'Step completed successfully' };
            
        } catch (error) {
            console.error(`Error executing step ${stepName}:`, error);
            return { status: 'error', message: error.message };
        }
    }

    addStepResultMessage(step, result) {
        let message = `✅ **${step.name} Complete**\n\n`;
        
        if (result.status === 'error') {
            message = `❌ **${step.name} Failed**\n\nError: ${result.message}`;
        } else {
            // Format result based on step type
            switch (step.name) {
                case 'Property Search':
                    message += `Found ${result.properties} properties from ${result.sources.join(', ')}`;
                    break;
                case 'Valuation Model':
                    message += `Estimated value: $${result.estimated_value.toLocaleString()}\n`;
                    message += `Confidence: ${(result.confidence * 100).toFixed(1)}%\n`;
                    message += `Range: $${result.range.low.toLocaleString()} - $${result.range.high.toLocaleString()}`;
                    break;
                case 'Image Analysis':
                    message += `Condition score: ${result.condition}/100\n`;
                    message += `Quality score: ${result.quality}/100\n`;
                    message += `Key features: ${result.features.join(', ')}`;
                    break;
                case 'Market Analysis':
                    message += `Median price: ${result.median_price}\n`;
                    message += `Trend: ${result.trend}\n`;
                    message += `Avg days on market: ${result.days_on_market}`;
                    break;
                default:
                    message += JSON.stringify(result, null, 2);
            }
        }
        
        this.addMessage(message, 'bot');
    }

    addWorkflowSummary() {
        const workflow = this.currentWorkflow;
        let summary = `🎉 **${workflow.type.charAt(0).toUpperCase() + workflow.type.slice(1)} Workflow Complete!**\n\n`;
        
        if (workflow.type === 'valuation' && workflow.results['Valuation Model']) {
            const valuation = workflow.results['Valuation Model'];
            summary += `**Property Valuation Summary:**\n`;
            summary += `• Estimated Value: $${valuation.estimated_value.toLocaleString()}\n`;
            summary += `• Confidence: ${(valuation.confidence * 100).toFixed(1)}%\n`;
            summary += `• Price Range: $${valuation.range.low.toLocaleString()} - $${valuation.range.high.toLocaleString()}\n\n`;
        }
        
        if (workflow.type === 'complete') {
            summary += `**Complete Analysis Summary:**\n`;
            if (workflow.results['Valuation Model']) {
                const valuation = workflow.results['Valuation Model'];
                summary += `• Valuation: $${valuation.estimated_value.toLocaleString()}\n`;
            }
            if (workflow.results['Image Analysis']) {
                const image = workflow.results['Image Analysis'];
                summary += `• Condition: ${image.condition}/100\n`;
            }
            if (workflow.results['Marketing Plan']) {
                const marketing = workflow.results['Marketing Plan'];
                summary += `• Marketing Budget: ${marketing.budget}\n`;
            }
        }
        
        summary += `\nWould you like me to explain any of these results in more detail or help you with the next steps?`;
        
        this.addMessage(summary, 'bot');
        
        // Save to workflow history
        this.workflowHistory.push({
            type: workflow.type,
            propertyInfo: workflow.propertyInfo,
            timestamp: new Date(),
            results: workflow.results
        });
        
        this.currentWorkflow = null;
    }

    async handleGeneralQuery(message) {
        // For general queries, we can use a simple rule-based response system
        // In production, this would call Bedrock for natural language processing
        
        const responses = {
            'hello': 'Hello! How can I help you with real estate analysis today?',
            'hi': 'Hi there! I\'m here to help with property valuations, market analysis, and sales recommendations.',
            'help': 'I can help you with:\n\n• Property valuations and price estimates\n• Market analysis and trends\n• Property condition assessments\n• Sales recommendations\n• Marketing strategies\n• Complete property evaluations\n\nJust describe what you\'d like to analyze!',
            'capabilities': 'I offer comprehensive real estate analysis including:\n\n🏠 **Property Valuation** - AI-powered price estimates\n📊 **Market Analysis** - Local market trends and insights\n🔍 **Property Analysis** - Image and text analysis\n💰 **Sales Strategy** - Pricing and marketing recommendations\n🎯 **Complete Workflows** - End-to-end property evaluation\n\nTry asking me to "valuate 123 Main Street" or "analyze the property at 456 Oak Ave!"',
            'default': 'I can help you with property valuations, market analysis, and sales recommendations. Try asking me to:\n\n• "Valuate 123 Main Street"\n• "Analyze the property at 456 Oak Avenue"\n• "What\'s my house worth at 789 Pine Street?"\n• "Help me sell my property at 321 Maple Drive"\n\nI\'ll guide you through the complete evaluation process!'
        };
        
        const lowerMessage = message.toLowerCase();
        let response = responses.default;
        
        // Check for keywords
        for (const [key, value] of Object.entries(responses)) {
            if (key !== 'default' && lowerMessage.includes(key)) {
                response = value;
                break;
            }
        }
        
        // Remove typing indicator and add response
        await new Promise(resolve => setTimeout(resolve, 1000));
        this.addMessage(response, 'bot');
    }
}

// Global functions for HTML onclick handlers
let chatAgent;

function toggleChat() {
    if (!chatAgent) {
        chatAgent = new BedrockChatAgent();
    }
    chatAgent.toggleChat();
}

function minimizeChat(event) {
    if (chatAgent) {
        chatAgent.minimizeChat(event);
    }
}

function closeChat(event) {
    if (chatAgent) {
        chatAgent.closeChat(event);
    }
}

function sendMessage() {
    if (chatAgent) {
        chatAgent.sendMessage();
    }
}

function handleChatKeyPress(event) {
    if (chatAgent) {
        chatAgent.handleChatKeyPress(event);
    }
}

// Initialize chat agent when page loads
document.addEventListener('DOMContentLoaded', () => {
    chatAgent = new BedrockChatAgent();
});
