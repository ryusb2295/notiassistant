<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, MOCK } from '../api'
import { currentSubscription, disablePush, enablePush, pushSupported } from '../push'
import Avatar from '../components/Avatar.vue'
import Icon from '../components/Icon.vue'

const ROLES = { admin: '관리자', staff: '담당자' }

const router = useRouter()
const user = ref(null)
const meta = ref(null)
const summary = ref(null)
const pushOn = ref(false)
const pushBusy = ref(false)
const pushMessage = ref('')

const roleLabel = computed(() => ROLES[user.value?.role])
const college = computed(() => meta.value?.departments.find((d) => d.name === user.value?.department)?.college)
const stats = computed(() => [
  { label: '구독 게시판', value: summary.value?.subscriptions, to: '/boards' },
  { label: '다가오는 일정', value: summary.value?.upcoming, to: '/schedule' },
  { label: '신청 현황', value: summary.value?.applications, to: '/me/applications' },
])

onMounted(async () => {
  ;[user.value, meta.value, summary.value] = await Promise.all([api.me(), api.meta(), api.summary()])
  pushOn.value = Boolean(await currentSubscription().catch(() => null))
})

async function togglePush() {
  pushBusy.value = true
  pushMessage.value = ''
  try {
    if (pushOn.value) await disablePush()
    else await enablePush()
    pushOn.value = !pushOn.value
    pushMessage.value = pushOn.value ? '새 공지와 마감 전날·당일에 휴대폰으로 알려드릴게요' : ''
  } catch (failure) {
    pushMessage.value = failure.message
  } finally {
    pushBusy.value = false
  }
}

async function logout() {
  await api.logout()
  router.push('/start')
}
</script>

<template>
  <header class="me-head"><h1 class="title-md">내 정보</h1></header>
  <main v-if="user" class="me-main">
    <section class="profile" aria-label="내 프로필">
      <div class="profile-top">
        <Avatar :src="user.has_avatar ? api.avatarUrl(user.avatar_type) : ''" :size="46" />
        <span class="profile-name">
          {{ user.name }}
          <span v-if="roleLabel" class="role" :class="`role-${user.role}`"><Icon name="shield" :size="12" :width="2.4" />{{ roleLabel }}</span>
        </span>
        <RouterLink to="/me/profile" class="profile-edit"><Icon name="settings" :size="15" />프로필 수정</RouterLink>
      </div>
      <div class="profile-bottom">
        <span>{{ college ? `(${college}) ` : '' }}{{ user.department }}</span>
        <span>{{ user.grade }}학년</span>
      </div>
    </section>

    <section class="stats" aria-label="내 활동 요약">
      <RouterLink v-for="item in stats" :key="item.label" :to="item.to" class="stat">
        <b>{{ item.value ?? '-' }}</b><span>{{ item.label }}</span>
      </RouterLink>
    </section>

    <nav v-if="user.is_admin" class="menu" aria-label="행정실">
      <span class="menu-title">행정실</span>
      <RouterLink to="/admin" class="menu-row"><Icon name="edit" /><span>공지 작성·게시 관리</span><Icon name="next" :size="16" /></RouterLink>
    </nav>

    <nav class="menu" aria-label="내 활동">
      <span class="menu-title">내 활동</span>
      <RouterLink to="/me/applications" class="menu-row"><Icon name="doc" /><span>신청 현황</span><Icon name="next" :size="16" /></RouterLink>
      <RouterLink to="/schedule" class="menu-row"><Icon name="calendar" /><span>내 일정</span><Icon name="next" :size="16" /></RouterLink>
      <RouterLink to="/alerts" class="menu-row"><Icon name="bell" /><span>알림함</span><span v-if="summary?.unread_alerts" class="menu-count">{{ summary.unread_alerts }}</span><Icon name="next" :size="16" /></RouterLink>
      <RouterLink to="/boards" class="menu-row"><Icon name="grid" /><span>구독 게시판</span><Icon name="next" :size="16" /></RouterLink>
      <a :href="api.icsUrl()" class="menu-row"><Icon name="download" /><span>캘린더 파일 받기</span><Icon name="next" :size="16" /></a>
    </nav>

    <nav class="menu" aria-label="설정">
      <span class="menu-title">설정</span>
      <button v-if="pushSupported" class="menu-row" role="switch" :aria-checked="pushOn" :disabled="pushBusy" @click="togglePush">
        <Icon name="bell" /><span>휴대폰 알림</span><span class="switch" aria-hidden="true"></span>
      </button>
      <div v-else-if="!MOCK" class="menu-row menu-note">
        <Icon name="bell" /><span>휴대폰 알림<small>홈 화면에 추가한 앱에서 켤 수 있어요</small></span>
      </div>
      <p v-if="pushMessage" class="menu-hint small" role="status">{{ pushMessage }}</p>
      <RouterLink to="/me/account" class="menu-row"><Icon name="lock" /><span>계정 관리</span><Icon name="next" :size="16" /></RouterLink>
      <RouterLink to="/privacy" class="menu-row"><Icon name="info" /><span>개인정보 처리 안내</span><Icon name="next" :size="16" /></RouterLink>
      <button class="menu-row" @click="logout"><Icon name="logout" /><span>로그아웃</span></button>
    </nav>

    <p v-if="meta" class="me-foot small">{{ meta.analyzer !== 'rules' ? `AI 분석 사용 중 · ${meta.model}` : '규칙 기반 분석 사용 중' }}</p>
  </main>
</template>
