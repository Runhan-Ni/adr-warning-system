<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'
import { useAuth } from '@/store/auth'
const { restore } = useAuth()
onMounted(restore)
</script>
