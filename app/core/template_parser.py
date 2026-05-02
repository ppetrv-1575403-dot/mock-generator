import re
import random
from typing import Any, Dict, Union
from datetime import datetime, timedelta
from faker import Faker

class TemplateParser:
    def __init__(self):
        self.faker = Faker(['ru_RU', 'en_US'])  # Поддержка русского и английского
        self._register_custom_functions()
    
    def _register_custom_functions(self):
        """Register custom template functions"""
        self.custom_functions = {
            'random_int': lambda *args: random.randint(
                int(args[0]) if args else 1,
                int(args[1]) if len(args) > 1 else 1000
            ),
            'random_float': lambda *args: round(random.uniform(
                float(args[0]) if args else 0.0,
                float(args[1]) if len(args) > 1 else 100.0
            ), 2),
            'random_bool': lambda: random.choice([True, False]),
            'random_choice': lambda *args: random.choice(args),
            'iso_date': lambda: datetime.now().isoformat(),
            'timestamp': lambda: int(datetime.now().timestamp()),
            'uuid': lambda: str(self.faker.uuid4()),
            'name': lambda: self.faker.name(),
            'email': lambda: self.faker.email(),
            'phone': lambda: self.faker.phone_number(),
            'address': lambda: self.faker.address(),
            'company': lambda: self.faker.company(),
            'text': lambda length=200: self.faker.text(max_nb_chars=length),
            'url': lambda: self.faker.url(),
            'ip': lambda: self.faker.ipv4(),
            'credit_card': lambda: self.faker.credit_card_number(),
        }
    
    def parse_template(self, template: Union[Dict, list, str], path_params: Dict[str, str] = None) -> Any:
        """
        Recursively parse template with {{function_name(args)}} placeholders
        """
        if isinstance(template, dict):
            return {key: self.parse_template(value, path_params) for key, value in template.items()}
        elif isinstance(template, list):
            return [self.parse_template(item, path_params) for item in template]
        elif isinstance(template, str):
            return self._replace_placeholders(template, path_params or {})
        else:
            return template
    
    def _replace_placeholders(self, text: str, path_params: Dict[str, str]) -> Any:
        """Replace placeholders in string"""
        # First, replace path parameters
        for key, value in path_params.items():
            text = text.replace(f"{{{{{key}}}}}", value)
        
        # Find and replace function calls
        pattern = r'\{\{(\w+)(?:\(([^)]*)\))?\}\}'
        
        def replacer(match):
            func_name = match.group(1)
            args_str = match.group(2)
            
            # Parse arguments
            args = []
            if args_str:
                # Simple argument parser (supports strings and numbers)
                for arg in re.split(r',\s*', args_str):
                    arg = arg.strip()
                    if arg.startswith("'") or arg.startswith('"'):
                        args.append(arg[1:-1])
                    elif '.' in arg:
                        try:
                            args.append(float(arg))
                        except ValueError:
                            args.append(arg)
                    else:
                        try:
                            args.append(int(arg))
                        except ValueError:
                            args.append(arg)
            
            # Try custom functions first
            if func_name in self.custom_functions:
                return str(self.custom_functions[func_name](*args))
            
            # Try Faker methods
            if hasattr(self.faker, func_name):
                return str(getattr(self.faker, func_name)(*args))
            
            return match.group(0)  # Return original if not found
        
        result = re.sub(pattern, replacer, text)
        
        # Try to convert to appropriate type
        if result.lower() == 'true':
            return True
        elif result.lower() == 'false':
            return False
        elif result.isdigit():
            return int(result)
        elif result.replace('.', '').isdigit():
            return float(result)
        
        return result