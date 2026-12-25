// ES5 syntax verification script
var fs = require('fs');

console.log('Reading index_v2.html...');
var html = fs.readFileSync('index_v2.html', 'utf8');

// Extract JavaScript
var scriptMatch = html.match(/<script>([\s\S]*)<\/script>/);
if (!scriptMatch) {
  console.log('✗ No script found');
  process.exit(1);
}

var script = scriptMatch[1];

// ES6+ patterns to check
var checks = [
  { name: 'const declarations', pattern: /\bconst\s+\w/, bad: true },
  { name: 'let declarations', pattern: /\blet\s+\w/, bad: true },
  { name: 'arrow functions', pattern: /\w+\s*=>\s*/, bad: true },
  { name: 'template literals', pattern: /`[^`]*\${/, bad: true },
  { name: 'spread operator', pattern: /\.\.\.\w/, bad: true },
  { name: 'destructuring', pattern: /\{[^}]+\}\s*=\s*/, bad: true },
  { name: 'var declarations', pattern: /\bvar\s+\w/, bad: false },
  { name: 'function declarations', pattern: /\bfunction\s+\w/, bad: false },
  { name: 'function expressions', pattern: /\w+\s*=\s*function/, bad: false }
];

console.log('\n=== ES5 Compatibility Check ===\n');

var hasErrors = false;
var goodFeatures = 0;

for (var i = 0; i < checks.length; i++) {
  var check = checks[i];
  var matches = script.match(check.pattern);
  var count = matches ? matches.length : 0;
  
  if (check.bad && count > 0) {
    console.log('✗ Found ' + count + ' ' + check.name);
    hasErrors = true;
  } else if (!check.bad && count > 0) {
    console.log('✓ Found ' + count + ' ' + check.name);
    goodFeatures++;
  }
}

console.log('\n=== Feature Summary ===\n');

// Check for specific patterns
var features = {
  'setInterval calls': (script.match(/setInterval\(/g) || []).length,
  'setTimeout calls': (script.match(/setTimeout\(/g) || []).length,
  'fetch API calls': (script.match(/fetch\(/g) || []).length,
  'addEventListener': (script.match(/addEventListener\(/g) || []).length,
  'querySelector': (script.match(/querySelector/g) || []).length,
  'Array methods (filter)': (script.match(/\.filter\(/g) || []).length
};

for (var key in features) {
  if (features[key] > 0) {
    console.log('  ' + key + ': ' + features[key]);
  }
}

console.log('\n=== Key Functions ===\n');

var keyFunctions = [
  'buildCarousel',
  'fetchPS5Status',
  'showSlide',
  'nextSlide',
  'updateIndicators',
  'goToSlide'
];

for (var j = 0; j < keyFunctions.length; j++) {
  var fn = keyFunctions[j];
  var exists = script.indexOf('function ' + fn) >= 0;
  console.log((exists ? '✓' : '✗') + ' ' + fn);
}

console.log('\n=== Result ===\n');

if (hasErrors) {
  console.log('✗ Code contains ES6+ features - NOT compatible with iOS 12.5.8');
  process.exit(1);
} else {
  console.log('✓ Code is ES5 compatible!');
  console.log('✓ Safe for iOS 12.5.8 (iPad Mini 2)');
  process.exit(0);
}
