Task: Script Generation Module
Goal: Take raw article and generate a structured video script using LLM.

Requirements:
- Input: JSON item from Source module.
- Provide a clear prompt asking for a 30-60 second Vietnamese script tailored for high school/university students.
- Output must be structured JSON:
```json
{
  "hook": "...",
  "body": "...",
  "ending": "...",
  "full_script": "...",
  "source_url": "...",
  "category": "news"
}
```
- Implement validation to ensure all fields are present and `full_script` is approx 100-150 words.
