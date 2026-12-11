<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, todayIso } from '../api'
import Icon from '../components/Icon.vue'
import { longDate } from '../format'

const router = useRouter()
const items = ref(null)
const error = ref('')

// 신청 예정인데 마감이 지난 것은 놓친 신청으로 따로 모은다. 예정은 마감이 가까운 순서.
const groups = computed(() => {
  if (!items.value) return []
  const today = todayIso()
  const missed = (item) => item.status === 'draft' && item.deadline && item.deadline < today
  const planned = items.value.filter((item) => item.status === 'draft' && !missed(item))
    .sort((a, b) => (a.deadline ?? '9999').localeCompare(b.deadline ?? '9999'))
  return [
    { label: '신청 예정', items: planned, tag: '신청 예정' },
    { label: '신청 완료', items: items.value.filter((item) => item.status === 'submitted'), tag: '신청 완료' },
    { label: '마감 지난 신청', items: items.value.filter(missed), tag: '마감', missed: true },
  ].filter((group) => group.items.length)
})

onMounted(async () => {
  try {
    items.value = await api.applications()
  } catch (failure) {
    error.value = failure.message
  }
})
</script>

<template>
  <header class="head back-head">
    <button class="icon-btn" aria-label="뒤로" @click="router.back()"><Icon name="back" :size="22" /></button>
    <div class="inner"><h1 class="title-md">신청 현황</h1></div>
  </header>
  <main class="main">
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <template v-for="group in groups" :key="group.label">
      <span class="section-label">{{ group.label }} {{ group.items.length }}</span>
      <RouterLink v-for="item in group.items" :key="item.notice_id" :to="`/notice/${item.notice_id}/apply`"
        class="card" :class="{ 'card-missed': group.missed }">
        <div class="card-top">
          <span class="small">{{ item.deadline ? `${longDate(item.deadline)} 마감` : '마감일 없음' }}</span>
          <span class="tag" :class="{ 'tag-info': item.status === 'submitted', 'tag-closed': group.missed }">{{ group.tag }}</span>
        </div>
        <span class="card-title">{{ item.title }}</span>
      </RouterLink>
    </template>
    <p v-if="items && !items.length" class="empty">공지 상세에서 신청하기를 누르고 표시하면 여기에 모여요</p>
  </main>
</template>
