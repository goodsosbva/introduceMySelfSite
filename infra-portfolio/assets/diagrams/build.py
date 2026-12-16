"""Build the three self-contained architecture illustrations for the case pages."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
import re
from xml.etree import ElementTree

import pymupdf


HERE = Path(__file__).parent
ICONS = HERE.parent / "icons"


@lru_cache
def icon(name):
    data = (ICONS / name).read_bytes()
    # PyMuPDF rasterizes some SVG gradients as black; keep the original file and
    # use its first gradient stop as a solid fallback in the embedded PNG.
    root = ElementTree.fromstring(data)
    for gradient in root.iter():
        if gradient.tag.rsplit("}", 1)[-1] not in {"linearGradient", "radialGradient"}:
            continue
        stop = next((item for item in gradient if item.tag.rsplit("}", 1)[-1] == "stop"), None)
        if stop is None:
            continue
        color = stop.get("stop-color")
        if not color:
            match = re.search(r"(?:^|;)\s*stop-color:\s*([^;]+)", stop.get("style", ""))
            color = match.group(1) if match else None
        if color:
            data = data.replace(f'url(#{gradient.get("id")})'.encode(), color.encode())
    document = pymupdf.open(stream=data, filetype="svg")
    page = document[0]
    scale = 192 / max(page.rect.width, page.rect.height)
    pixels = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
    data = b64encode(pixels.tobytes("png")).decode("ascii")
    document.close()
    return f"data:image/png;base64,{data}"


def zone(x, y, w, h, title):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" '
        'fill="#ffffff" fill-opacity=".78" stroke="#b8cce2" stroke-width="1.5" stroke-dasharray="6 6"/>'
        f'<text class="zone" x="{x+20}" y="{y+24}" fill="#55769a" font-size="12" font-weight="700" font-family="Malgun Gothic, sans-serif" letter-spacing="1.2">{escape(title)}</text>'
    )


def node(x, y, title, detail, image, *, wide=False):
    width, height = (75, 37) if wide else (56, 56)
    offset_x = x - width / 2
    offset_y = y - height / 2
    return (
        f'<g><rect x="{x-43}" y="{y-43}" width="86" height="86" rx="19" '
        'fill="#ffffff" stroke="#c7d9eb" stroke-width="1.5" filter="url(#shadow)"/>'
        f'<image href="{icon(image)}" x="{offset_x}" y="{offset_y}" width="{width}" height="{height}"/>'
        f'<text class="node-title" x="{x}" y="{y+67}" text-anchor="middle" fill="#102849" font-size="18" font-weight="700" font-family="Malgun Gothic, sans-serif">{escape(title)}</text>'
        f'<text class="node-detail" x="{x}" y="{y+88}" text-anchor="middle" fill="#637b94" font-size="12" font-family="Malgun Gothic, sans-serif">{escape(detail)}</text></g>'
    )


def file_node(x, y):
    return (
        f'<g><rect x="{x-43}" y="{y-43}" width="86" height="86" rx="19" '
        'fill="#ffffff" stroke="#c7d9eb" stroke-width="1.5" filter="url(#shadow)"/>'
        f'<path d="M{x-17} {y-26} H{x+10} L{x+23} {y-13} V{y+26} H{x-17} Z" '
        'fill="#e6f1fc" stroke="#4d82b5" stroke-width="2"/>'
        f'<path d="M{x+10} {y-26} V{y-13} H{x+23}" fill="none" stroke="#4d82b5" stroke-width="2"/>'
        f'<text class="file-mark" x="{x+2}" y="{y+8}" text-anchor="middle" fill="#3b70a6" font-size="12" font-weight="700" font-family="Malgun Gothic, sans-serif">TAR</text>'
        f'<text class="node-title" x="{x}" y="{y+67}" text-anchor="middle" fill="#102849" font-size="18" font-weight="700" font-family="Malgun Gothic, sans-serif">외부 이미지</text>'
        f'<text class="node-detail" x="{x}" y="{y+88}" text-anchor="middle" fill="#637b94" font-size="12" font-family="Malgun Gothic, sans-serif">반입할 파일</text></g>'
    )


def route(d, color="blue", *, dashed=False):
    colors = {"blue": "#4d84bc", "red": "#cf655f", "green": "#2d8c7b"}
    dash = ' stroke-dasharray="7 6"' if dashed else ""
    x = y = 0
    direction = "right"
    for command, first, second in re.findall(r"([MHV])\s*(-?\d+(?:\.\d+)?)(?:\s+(-?\d+(?:\.\d+)?))?", d):
        value = float(first)
        if command == "M":
            x, y = value, float(second)
        elif command == "H":
            direction = "right" if value > x else "left"
            x = value
        else:
            direction = "down" if value > y else "up"
            y = value
    if direction == "right":
        arrow = f"M{x-9:g} {y-4.5:g} L{x:g} {y:g} L{x-9:g} {y+4.5:g}"
    elif direction == "left":
        arrow = f"M{x+9:g} {y-4.5:g} L{x:g} {y:g} L{x+9:g} {y+4.5:g}"
    elif direction == "down":
        arrow = f"M{x-4.5:g} {y-9:g} L{x:g} {y:g} L{x+4.5:g} {y-9:g}"
    else:
        arrow = f"M{x-4.5:g} {y+9:g} L{x:g} {y:g} L{x+4.5:g} {y+9:g}"
    return (
        f'<path d="{d}" fill="none" stroke="{colors[color]}" stroke-width="2.5" '
        f'stroke-linecap="round" stroke-linejoin="round"{dash}/>'
        f'<path d="{arrow}" fill="none" stroke="{colors[color]}" stroke-width="2.5" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def tag(x, y, text, color="blue"):
    colors = {"blue": ("#e9f2fb", "#2e669d"), "red": ("#fff0ee", "#ad4d48"), "green": ("#e8f6f1", "#237460")}
    fill, ink = colors[color]
    width = max(82, len(text) * 14 + 22)
    return (
        f'<g><rect x="{x-width/2}" y="{y-16}" width="{width}" height="32" rx="16" fill="{fill}"/>'
        f'<text class="tag" x="{x}" y="{y+5}" text-anchor="middle" fill="{ink}" font-size="12" font-weight="700" font-family="Malgun Gothic, sans-serif">{escape(text)}</text></g>'
    )


def page(title, subtitle, body, note):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="610" viewBox="0 0 1000 610" role="img" aria-labelledby="title description">
<title id="title">{escape(title)}</title><desc id="description">{escape(subtitle)} {escape(note)}</desc>
<defs>
  <filter id="shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="7" stdDeviation="8" flood-color="#15375d" flood-opacity=".10"/></filter>
</defs>
<rect width="1000" height="610" rx="20" fill="#f7fbff"/>
<path d="M20 0 H980 Q1000 0 1000 20 V78 H0 V20 Q0 0 20 0" fill="#173254"/>
<text class="heading" x="36" y="37" fill="#ffffff" font-size="21" font-weight="700" font-family="Malgun Gothic, sans-serif">{escape(title)}</text>
<text class="subheading" x="36" y="60" fill="#aec9e8" font-size="12" font-family="Malgun Gothic, sans-serif" letter-spacing="1.4">{escape(subtitle)}</text>
{body}
<text class="note" x="36" y="591" fill="#526d89" font-size="13" font-family="Malgun Gothic, sans-serif">{escape(note)}</text>
</svg>'''


gitops = "".join([
    zone(34, 102, 218, 245, "SOURCE CONTROL"),
    zone(278, 102, 456, 245, "DEPLOYMENT CONTROL"),
    zone(34, 373, 218, 200, "IMAGE REGISTRY"),
    zone(278, 373, 688, 200, "KUBERNETES RUNTIME"),
    route("M185 205 H345", "red", dashed=True),
    route("M435 205 H580"),
    route("M670 205 H705 V352 H785 V415"),
    route("M375 467 H185", "red", dashed=True),
    route("M465 467 H740"),
    tag(266, 163, "저장소 인증 실패", "red"),
    tag(520, 163, "Sync 재개"),
    tag(280, 425, "Pull 401", "red"),
    tag(620, 425, "인증 갱신 후 기동"),
    node(140, 205, "GitLab", "저장소", "gitlab-original.svg"),
    node(390, 205, "Argo CD", "Git 동기화", "argocd-original.svg"),
    node(625, 205, "Deployment", "새 Pod 요청", "kubernetes-original.svg"),
    node(140, 467, "Harbor", "이미지 저장소", "harbor-original.svg"),
    node(420, 467, "워커 노드", "containerd", "linux-plain.svg"),
    node(785, 467, "신규 Pod", "이미지 수신", "kubernetes-original.svg"),
])


image_patch = "".join([
    zone(34, 105, 220, 455, "EXTERNAL DELIVERY"),
    zone(282, 105, 684, 455, "CLOSED NETWORK"),
    route("M185 270 H335"),
    route("M425 270 H610", "green"),
    route("M700 270 H722 V370 H860 V410"),
    route("M425 300 H475 V455 H610"),
    route("M700 455 H814"),
    tag(265, 228, "SFTP 반입"),
    tag(520, 228, "Push 주소", "green"),
    tag(802, 330, "Pull 주소"),
    tag(520, 415, "image 필드 변경"),
    file_node(140, 270),
    node(380, 270, "작업 노드", "nerdctl 적재", "linux-plain.svg"),
    node(655, 270, "Nexus", "내부 레지스트리", "nexus-repository.svg", wide=True),
    node(655, 455, "Deployment", "새 이미지 지정", "kubernetes-original.svg"),
    node(860, 455, "신규 Pod", "롤아웃 확인", "kubernetes-original.svg"),
])


def small_node(x, y, title, image):
    return (
        f'<g><rect x="{x-34}" y="{y-34}" width="68" height="68" rx="14" fill="#fff" '
        'stroke="#c7d9eb" stroke-width="1.5" filter="url(#shadow)"/>'
        f'<image href="{icon(image)}" x="{x-27}" y="{y-27}" width="54" height="54"/>'
        f'<text class="node-detail" x="{x}" y="{y+55}" text-anchor="middle" fill="#637b94" font-size="12" font-family="Malgun Gothic, sans-serif">{escape(title)}</text></g>'
    )


security = "".join([
    zone(302, 100, 660, 135, "PLATFORM JVM / HELM VALUES"),
    zone(302, 254, 660, 135, "JAVA APPLICATION / BASE IMAGE"),
    zone(302, 408, 660, 135, "REACT SERVICE / BUILD & RUNTIME"),
    route("M175 300 H240 V166 H336"),
    route("M175 300 H336"),
    route("M175 300 H240 V474 H336"),
    route("M700 166 H765"),
    route("M700 320 H772"),
    route("M700 474 H779"),
    '<g><rect x="78" y="254" width="98" height="92" rx="20" fill="#e9f2fb" stroke="#a8c5e1"/>'
    '<path d="M127 268 L152 278 V298 C152 317 140 330 127 335 C114 330 102 317 102 298 V278 Z" '
    'fill="#fff" stroke="#4d84bc" stroke-width="3"/>'
    '<path d="M116 300 L125 309 L140 289" fill="none" stroke="#2d8c7b" stroke-width="3"/>'
    '<text class="node-title" x="127" y="374" text-anchor="middle" fill="#102849" font-size="18" font-weight="700" font-family="Malgun Gothic, sans-serif">보안 점검 요청</text></g>',
    small_node(390, 166, "Jenkins", "jenkins-original.svg"),
    small_node(520, 166, "SonarQube", "sonarqube-original.svg"),
    small_node(650, 166, "Helm 값", "helm-original.svg"),
    small_node(390, 320, "Java", "java-original.svg"),
    small_node(520, 320, "기반 이미지", "docker-original.svg"),
    small_node(650, 320, "Kubernetes", "kubernetes-original.svg"),
    small_node(390, 474, "React", "react-original.svg"),
    small_node(520, 474, "Node", "nodejs-original.svg"),
    small_node(650, 474, "NGINX", "nginx-original.svg"),
    tag(855, 166, "JVM 옵션 확인"),
    tag(855, 320, "새 이미지 확인"),
    tag(855, 474, "컨테이너 확인"),
    tag(869, 45, "변경안 설계", "green"),
])


outputs = {
    "gitops-architecture.svg": page("GitOps 배포 경로", "TWO AUTHENTICATION BOUNDARIES", gitops, "붉은 점선: 진단 당시 실패 지점   파란 선: 복구 후 확인한 배포 경로"),
    "image-patch-architecture.svg": page("폐쇄망 이미지 교체 경로", "PUSH ADDRESS AND PULL ADDRESS", image_patch, "작업 노드의 Push 경로와 Pod의 Pull 경로를 나눠 확인했습니다."),
    "security-plan-architecture.svg": page("보안 패치 변경 위치", "DESIGN SCOPE, NOT DEPLOYMENT RESULT", security, "설계한 변경과 검증 범위를 나타낸 그림이며 전체 배포 완료를 뜻하지 않습니다."),
}

for filename, content in outputs.items():
    (HERE / filename).write_text(content, encoding="utf-8")
    print(filename)
