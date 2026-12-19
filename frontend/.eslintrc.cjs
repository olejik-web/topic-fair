require('@rushstack/eslint-patch/modern-module-resolution')

module.exports = {
  root: true,
  ignorePatterns: ['dist/', 'node_modules/', 'coverage/'],
  env: {
    node: true,
    browser: true,
    es2021: true,
  },
  extends: ['eslint:recommended', 'plugin:vue/vue3-recommended', 'plugin:prettier/recommended'],
  parserOptions: {
    ecmaVersion: 'latest',
  },
  rules: {
    // Здесь можно переопределить правила:
    'vue/multi-word-component-names': 'off', // разрешает названия компонентов из одного слова (Login.vue)
  },
}
