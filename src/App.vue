<template>
  <div class="app-shell">
    <Sidebar />
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import Sidebar from './components/Sidebar.vue'
</script>

<style>
.app-shell {
  display: flex;
  min-height: 100vh;
  background: #f5f5f8;
}
.main-content {
  flex: 1;
  overflow-y: auto;
  min-height: 100vh;
}
</style>
