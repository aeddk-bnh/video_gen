# Script Generation Prompts

This directory contains prompt templates for the AI-powered script generation pipeline.

## Usage

These prompts are embedded in the `ScriptGeneratorService` but are documented here for:
- Reference and understanding
- Tuning and optimization
- Version control of prompt changes

## Prompt Engineering Guidelines

### System Prompt Structure

The system prompt defines the LLM's role and output format:

1. **Role Definition**: "You are an expert video scriptwriter..."
2. **Output Format**: Strict JSON schema specification
3. **Scene Requirements**: Structure and constraints
4. **Visual Guidelines**: Image prompt best practices
5. **Quality Standards**: Narrative and coherence rules

### User Prompt Structure

The user prompt provides:

1. **Requirements**: Word count, scene count, language
2. **Source Content**: The transcript to transform
3. **Instructions**: Step-by-step generation process
4. **Output Schema**: Reminder of expected format

## Optimization Tips

### For Better Image Prompts

- Use cinematic terminology (e.g., "wide angle", "soft lighting")
- Avoid mentioning people's faces directly
- Focus on environments and abstract concepts
- Include mood and atmosphere descriptors

### For Better Narration

- Maintain conversational tone
- Use active voice
- Create natural transitions between scenes
- Balance information density with engagement

### For Duration Accuracy

- Calculate based on actual word count
- Account for pauses and emphasis
- Target 140-160 WPM for natural speech
- Keep scenes between 3-10 seconds

## Version History

### v0.1.0 (Current)
- Initial prompt structure
- JSON-only output format
- Scene-based generation
- Visual style parameterization
