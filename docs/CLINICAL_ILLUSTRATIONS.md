# 临床医学配图说明与图源登记

> 适用项目：《假如你今天在普通人救命值班》  
> 本页说明配图的渲染位置、防透题规则、开放授权要求，并登记第二批新增的 23 张真实临床范例图。  
> 登记日期：2026-12-29（Asia/Shanghai）。

## 一、图片在哪里显示

游戏只读取两个位置，统一按宽 **480px** 等比缩放：

| JSON 字段 | 显示位置 | 适用内容 |
|---|---|---|
| `case["illustration"]` | 开局题面下方 | 图片干净无诊断文字/箭头/水印，且检查或体征在开局已经呈现 |
| `case["stages"][1]["illustration"]` | 第 1 阶段作答后、第 2 阶段病情演进卡中 | 带导联/设备参数/铅字/定位像等文字标记，或只有追问、第 2 阶段才查出的检查/体征 |
| `clue.illustration` | **不渲染** | 禁止写入 |

一个病例最多使用这两处图片；本次新增的 23 张为每例 1 张。

### 放位铁律

- 开局放 `case` 必须同时满足：图像纯净；该检查/体征已经在 `scene`、`soup_surface`、`initial_vitals`、`opening_quote` 等开局信息中出现；图像露出后不会提前提示需要点击 `stages[0].clues` 才能发现的线索。
- 以下情况必须放 `stages[1]`：
  - 图上有诊断文字、导联字母、机器参数、放射科铅字、定位像、圈注或箭头；
  - 检查/皮损是在 `stages[0].clues` 或 `stages[1]` 才查到/出现的；
  - 图片只是教学示意，或存在侧别、节段、大小等不能完全对应题干的情况。
- 真实临床图片优先选用临床教材级、克制、干净的画面；**拒绝过于血腥/恐怖的内容**，包括鲜血、开放伤口、骨外露、坏死组织、严重眼球外伤等。

## 二、图源、许可与命名

- 只使用开放授权的真实医学范例图源：Wikimedia Commons（优先）、CDC PHIL（Public domain）、Open-i / PMC Open Access。
- 许可仅接受：Public domain、CC0、CC BY、CC BY-SA。
- 文件命名使用全英文 `snake_case`，保存到 `assets/illustrations/`，JSON 写入相对路径 `illustrations/<文件名>`；扩展名与真实图像格式一致。
- 宽度控制在 640–1000px，避免超长竖图。带诊断标签或箭头的图不被当成“纯净图”使用。
- 每张图下载后均需打开目视检查，确认不是错误页、无明显水印、征象对应目标病例；第二批 23 张均已逐张目视核验。
- 每一张真实图片仍受其原始许可约束，不因本项目许可证而改变权属；再分发时请保留本页的作者与许可信息。

## 三、第二批新增图片（23 张）

- 新增：23 张（原有 29 张未被覆盖；本批不修改任何旧图）
- 最终放位：`case` 3 张，`stage_1` 20 张
- 模态：ECG 2、CT/MRI 2、X线/胸片 4、超声 3、内镜 2、眼底 2、皮肤/外眼 6、血涂片 2

### 3.1 目标病例与最终放位

| 文件名 | 模态 | 目标包 / 病例 ID | 放位 |
|---|---|---|---|
| `ecg_atrial_fibrillation_rvr.png` | ECG | `clinical_traps_medium.json` / `med_atrial_fib_rate_anticoag` | `stage_1` |
| `ecg_inferior_stemi.jpg` | ECG | `hardcore_mimics_hard.json` / `hard_diabetic_silent_mi` | `stage_1` |
| `hrct_ipf_uip_pattern.png` | CT/MRI | `opd_specialty_triage_medium.json` / `st07_idiopathic_pulmonary_fibrosis` | `stage_1` |
| `mri_lumbar_epidural_abscess.jpg` | CT/MRI | `hardcore_mimics_hard.json` / `hard_spinal_epidural_abscess` | `stage_1` |
| `xray_tibial_shaft_fracture.jpg` | X-ray/CXR | `emergency_trauma_surgical_medium.json` / `eme_open_tibial_fracture` | `stage_1` |
| `cxr_congestive_heart_failure.jpg` | X-ray/CXR | `chronic_pharma_hard.json` / `pharma_nsaid_heart_failure` | `stage_1` |
| `cxr_ards_bilateral_opacities.jpg` | X-ray/CXR | `inpatient_subspecialty_medium.json` / `sub_icu_ards_prone` | `stage_1` |
| `us_acute_cholecystitis_gallstones.jpg` | Ultrasound | `emergency_trauma_surgical_medium.json` / `eme_acute_cholecystitis` | `stage_1` |
| `us_hydronephrosis_kidney.jpg` | Ultrasound | `emergency_acute_medicine_medium.json` / `eme_ureteral_colic` | `stage_1` |
| `us_thyroid_nodule.jpg` | Ultrasound | `hospital_lab_guide_medium.json` / `lab_thyroid_nodule_tirads3` | `stage_1` |
| `colonoscopy_ileocecal_crohn.jpg` | Endoscopy | `opd_clinical_differential_medium.json` / `cd04_crohn_disease_ileocecal` | `stage_1` |
| `colonoscopy_pedunculated_polyp_resection.jpg` | Endoscopy | `outpatient_consult_easy.json` / `easy_hemorrhoids_vs_crc_red_flag` | `stage_1` |
| `fundus_glaucomatous_optic_disc.jpg` | Fundus | `opd_specialty_triage_medium.json` / `st06_primary_open_angle_glaucoma` | `stage_1` |
| `fundus_diabetic_retinopathy.jpg` | Fundus | `adult_consultation_medium.json` / `consult_diabetic_retinopathy_screening` | `stage_1` |
| `skin_secondary_syphilis_palms.jpg` | Skin/External eye | `intl_classic_cases_easy.json` / `intl_easy_secondary_syphilis` | `case` |
| `skin_scabies_hand_papules.jpg` | Skin/External eye | `intl_classic_cases_easy.json` / `intl_easy_scabies` | `case` |
| `skin_acral_melanoma_sole.jpg` | Skin/External eye | `opd_clinical_differential_medium.json` / `cd10_acral_melanoma_sole` | `stage_1` |
| `eye_subconjunctival_hemorrhage.jpg` | Skin/External eye | `everyday_clinic_easy.json` / `easy_subconjunctival_hemorrhage_consult` | `stage_1` |
| `oral_leukoplakia_lateral_tongue.jpg` | Skin/External eye | `opd_specialty_triage_medium.json` / `st10_oral_leukoplakia_dysplasia` | `stage_1` |
| `eye_acute_angle_closure_glaucoma.jpg` | Skin/External eye | `intl_classic_cases_medium.json` / `intl_glaucoma_atropine_trap` | `case` |
| `blood_smear_cml.jpg` | Blood smear | `opd_clinical_differential_medium.json` / `cd06_chronic_myeloid_leukemia` | `stage_1` |
| `blood_smear_plasmodium_falciparum.jpg` | Blood smear | `intl_classic_cases_easy.json` / `intl_easy_malaria_travel_fever` | `stage_1` |
| `xray_myeloma_skull_lytic_lesions.png` | X-ray/CXR | `opd_specialty_triage_medium.json` / `st04_multiple_myeloma_opd` | `stage_1` |

### 3.2 逐图放位理由

- **房颤心电图**：心电图是 `stages[0].clues` 才回报的内容，且带导联字母，放第 2 阶段。
- **下壁 STEMI 心电图**：床旁 12 导联是阶段 1 追问后才回报，图上有设备参数，放第 2 阶段。
- **IPF HRCT**：1 周后复诊 HRCT 才出现，带 L 方向标记与定位像，放第 2 阶段。
- **腰段硬膜外脓肿 MRI**：急诊 MRI 在阶段 1 才回报；源图为腰段示例，病例为胸腰段，放第 2 阶段作教学对照。
- **胫骨骨折 X 线**：X 线虽在开局数据中，但图上有 R/S 放射科技师铅字，按保守规则放第 2 阶段；图像不对应开放伤口外观。
- **心衰胸片**：胸片是阶段 1 线索中才取得，放第 2 阶段。
- **ARDS 胸片**：床旁胸片在阶段 1 线索中回报，图上有设备技术文字，放第 2 阶段。
- **急性胆囊炎超声**：腹部超声在阶段 1 线索中回报，放第 2 阶段。
- **肾积水超声**：超声只在第 2 阶段随访方案中出现，且图上有机器参数、未标侧别，放第 2 阶段。
- **甲状腺结节超声**：开局虽写了超声结果，但图上有机器参数与 RIGHT 字样、分辨率一般，放第 2 阶段。
- **回盲部克罗恩肠镜**：肠镜在阶段 1 的 1 周后检查回报中才出现，放第 2 阶段。
- **结肠息肉切除肠镜**：息肉发现与切除在阶段 1 肠镜结果中才出现，三连幅图无文字，放第 2 阶段。
- **青光眼视盘**：杯盘比与眼底照相在阶段 1 线索中才给出，放第 2 阶段。
- **糖尿病视网膜病变眼底**：散瞳眼底在阶段 1 线索中才回报，且为多面板图裁切版，放第 2 阶段。
- **二期梅毒掌跖疹**：开局即描述手掌暗红斑，图面干净、双侧手掌受累，放开局。
- **疥疮手部丘疹**：开局即描述指缝/腕部丘疹与抓痕，图面干净，放开局。
- **足底肢端黑色素瘤**：开局即描述右足底色素斑，图面干净；具体病灶比病例小、未见中央糜烂结痂，仅作典型外观示意；**终审后移至第 2 阶段**，避免用示意图替代开局真实皮损。
- **球结膜下出血**：开局即描述右眼颞侧出血，但源图未注明侧别、外观可能为左眼；**终审后移至第 2 阶段**，仅作典型外观示意。
- **舌缘口腔白斑**：开局即描述右舌缘红白斑，但源图病理标注为左舌 1 cm 白斑，与题干侧别/大小不同；**终审后移至第 2 阶段**，仅作典型外观示意。
- **急性闭角型青光眼外眼照**：开局即写右眼充血、角膜雾状、瞳孔散大；源图为双眼对比照，右眼异常，放开局。
- **CML 血涂片**：外周血涂片人工分类在阶段 1 线索中才回报，放第 2 阶段。
- **恶性疟血涂片**：厚/薄血膜镜检在阶段 1 线索中才回报，放第 2 阶段。
- **多发性骨髓瘤颅骨 X 线**：颅骨 X 线未在开局或阶段 1 线索中直接给出，放第 2 阶段避免透题。

### 3.3 逐图来源、许可与署名

| 文件名 | 图源（Commons 文件页） | 许可 | 作者 / 署名 |
|---|---|---|---|
| `ecg_atrial_fibrillation_rvr.png` | [File:ECG Atrial Fibrillation.svg](https://commons.wikimedia.org/wiki/File:ECG_Atrial_Fibrillation.svg) | CC BY-SA 4.0 | Ewingdo; vectorised and touched up by Marnanel |
| `ecg_inferior_stemi.jpg` | [File:Inferior and RtV MI 12 lead.jpg](https://commons.wikimedia.org/wiki/File:Inferior_and_RtV_MI_12_lead.jpg) | CC BY-SA 4.0 | James Heilman, MD |
| `hrct_ipf_uip_pattern.png` | [File:Pulmon fibrosis.PNG](https://commons.wikimedia.org/wiki/File:Pulmon_fibrosis.PNG) | CC BY-SA 3.0 | Drriad |
| `mri_lumbar_epidural_abscess.jpg` | [File:MRI of the lumbar spine with abscess in the posterior epidural space, causing cauda equina syndrome.jpg](https://commons.wikimedia.org/wiki/File:MRI_of_the_lumbar_spine_with_abscess_in_the_posterior_epidural_space,_causing_cauda_equina_syndrome.jpg) | CC BY 4.0 | Jing Jing Chan and Jen Jen Oh |
| `xray_tibial_shaft_fracture.jpg` | [File:Fractured TIBIA FIBULA 01-15 1.jpg](https://commons.wikimedia.org/wiki/File:Fractured_TIBIA_FIBULA_01-15_1.jpg) | CC BY-SA 3.0 | Tsu Dho Nimh（上传者；原摄影者机器可读信息缺失） |
| `cxr_congestive_heart_failure.jpg` | [File:Chest radiograph of a lung with Kerley B lines.jpg](https://commons.wikimedia.org/wiki/File:Chest_radiograph_of_a_lung_with_Kerley_B_lines.jpg) | CC0 | Mikael Häggström |
| `cxr_ards_bilateral_opacities.jpg` | [File:ARDS X-Ray.jpg](https://commons.wikimedia.org/wiki/File:ARDS_X-Ray.jpg) | CC BY-SA 3.0 | Samir |
| `us_acute_cholecystitis_gallstones.jpg` | [File:Ultrasonography of cholecystitis.jpg](https://commons.wikimedia.org/wiki/File:Ultrasonography_of_cholecystitis.jpg) | CC0 | Mikael Häggström, M.D. |
| `us_hydronephrosis_kidney.jpg` | [File:Ultrasound Scan ND 110202104232 1046290.jpg](https://commons.wikimedia.org/wiki/File:Ultrasound_Scan_ND_110202104232_1046290.jpg) | CC BY-SA 3.0 | Nevit Dilmen |
| `us_thyroid_nodule.jpg` | [File:Thyroid ultrasound 110304095541 0957060.jpg](https://commons.wikimedia.org/wiki/File:Thyroid_ultrasound_110304095541_0957060.jpg) | CC BY-SA 3.0 | Nevit Dilmen |
| `colonoscopy_ileocecal_crohn.jpg` | [File:Probable ileocolic Crohn's disease, colonoscopy.jpg](https://commons.wikimedia.org/wiki/File:Probable_ileocolic_Crohn%27s_disease,_colonoscopy.jpg) | CC0 | Jmarchn |
| `colonoscopy_pedunculated_polyp_resection.jpg` | [File:Polypectomy.jpg](https://commons.wikimedia.org/wiki/File:Polypectomy.jpg) | CC BY-SA 3.0 | Gilo1969 |
| `fundus_glaucomatous_optic_disc.jpg` | [File:Glaukompapille2.jpg](https://commons.wikimedia.org/wiki/File:Glaukompapille2.jpg) | CC BY-SA 3.0 | Snoop at German Wikipedia |
| `fundus_diabetic_retinopathy.jpg` | [File:Fundus - diabetic retinopathy.png](https://commons.wikimedia.org/wiki/File:Fundus_-_diabetic_retinopathy.png) | CC BY 4.0 | Shaofeng Hao, Changyan Liu, Na Li, Yanrong Wu, Dongdong Li, Qingyue Gao, Ziyou Yuan, Guanyan Li, Huilin Li, Jianzhou Yang, Shengfu Fan（PLoS One 2022;17:e0275983） |
| `skin_secondary_syphilis_palms.jpg` | [File:Secondary Syphilis on palms CDC 6809 lores.rsh.jpg](https://commons.wikimedia.org/wiki/File:Secondary_Syphilis_on_palms_CDC_6809_lores.rsh.jpg) | Public domain | CDC / Robert Sumpter（PHIL #6809） |
| `skin_scabies_hand_papules.jpg` | [File:Acarodermatitis Hand.jpg](https://commons.wikimedia.org/wiki/File:Acarodermatitis_Hand.jpg) | CC BY-SA 3.0 | Sven Teschke |
| `skin_acral_melanoma_sole.jpg` | [File:Melanoma (1).jpg](https://commons.wikimedia.org/wiki/File:Melanoma_(1).jpg) | Public domain | Kelly Nelson（NCI） |
| `eye_subconjunctival_hemorrhage.jpg` | [File:SubconjunctivalHaemorrhage.jpeg](https://commons.wikimedia.org/wiki/File:SubconjunctivalHaemorrhage.jpeg) | CC BY-SA 4.0 | JeffUK（English Wikipedia） |
| `oral_leukoplakia_lateral_tongue.jpg` | [File:Severe dysplasia.jpg](https://commons.wikimedia.org/wiki/File:Severe_dysplasia.jpg) | CC BY-SA 4.0 | Coronation Dental Specialty Group |
| `eye_acute_angle_closure_glaucoma.jpg` | [File:Acute angle closure glaucoma.JPG](https://commons.wikimedia.org/wiki/File:Acute_angle_closure_glaucoma.JPG) | CC BY-SA 3.0 | James Heilman, MD |
| `blood_smear_cml.jpg` | [File:Chronic Myeloid Leukemia smear 2009-04-09.JPG](https://commons.wikimedia.org/wiki/File:Chronic_Myeloid_Leukemia_smear_2009-04-09.JPG) | CC BY-SA 3.0 | Paulo Henrique Orlandi Mourao |
| `blood_smear_plasmodium_falciparum.jpg` | [File:Malaria falciparum ring forms.jpg](https://commons.wikimedia.org/wiki/File:Malaria_falciparum_ring_forms.jpg) | CC BY-SA 4.0 | Dr Graham Beards |
| `xray_myeloma_skull_lytic_lesions.png` | [File:MMPlainSkull.png](https://commons.wikimedia.org/wiki/File:MMPlainSkull.png) | CC BY-SA 4.0 | James Heilman, MD |

> 许可链接：CC BY-SA 3.0 <https://creativecommons.org/licenses/by-sa/3.0/>；CC BY-SA 4.0 <https://creativecommons.org/licenses/by-sa/4.0/>；CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>；CC0 <https://creativecommons.org/publicdomain/zero/1.0/>。

## 四、筛选与排除说明

- 已按“不过度血腥/恐怖”排除：开放性胫骨临床照片（骨外露、鲜血）、前房积血、带鲜血或坏死组织嫌疑的内镜候选；没有把坏死性筋膜炎、焦痂近景、脓性分泌物过多的图片放入题库。
- 因有鼠标光标、屏幕翻拍、红色箭头或诊断文字而放弃：基底节出血 CT、部分小肠梗阻片/CT、结核空洞胸片、部分心包炎/HSV 脑炎/HOCM/心内膜炎/乳腺 Paget 候选。
- 因太小或标注过多而放弃：食管静脉曲张高质量无标注内镜等。
- 部分入选图为典型教学示意：腰段硬膜外脓肿 MRI（非胸腰段）、肾积水超声（未标侧别、程度偏中度）、甲状腺结节超声（650×560、带机器参数）、胫骨骨折 X 线（带 R/S 铅字）、足底黑色素瘤（病灶较小、未见中央糜烂）等；已在 JSON 中保守放第 2 阶段或按上述规则处理。

## 五、如何新增/替换一张图

1. 先确认目标病例的 `case.illustration` 与 `stages[1].illustration` 为空，避免覆盖已有图。
2. 从开放授权源下载原图或合规缩略图，宽度 640–1000px；保存到 `assets/illustrations/` 的英文 snake_case 文件名。
3. 目视核验水印、诊断文字、箭头、血腥程度、病灶侧别及征象；不确定就换图或跳过。
4. 按放位规则写入 `case["illustration"]` 或 `case["stages"][1]["illustration"]`；不要写 `clue.illustration`。
5. 更新本页的来源、许可、作者与放位理由。
6. 运行：

```powershell
python tools/validate_pack.py --all
python tools/audit_outcome_logic.py
python main.py --smoke-test
git diff --stat
```

## 六、其他批次图片

本页登记的是 2026-12-29 第二批新增的 23 张真实图。目前 `assets/illustrations/` 共 **57 张**图片、**57 道病例**已配图；仓库内还保留了更早批次与远端合并的临床配图（含 `tools/build_illustrations.py` 生成的机制示意图）；它们继续沿用各自文件页的开放许可，当前批次未覆盖或修改这些旧图。新增或整理旧图时，可按第五节流程补充登记，勿删除原有署名信息。

## 七、急诊分诊与留观安全篇新增配图（4 张）

| 文件名 | 来源文件 | 许可 | 作者 | 目标病例 | 放位 |
|---|---|---|---|---|---|
| `mastoiditis_subperiosteal_abscess.jpg` | [File:Mastoiditis1.jpg](https://commons.wikimedia.org/wiki/File:Mastoiditis1.jpg) | CC BY-SA 3.0 | B. Welleschik | `triage_observation_safety_mixed.json` / `tri_acute_mastoiditis_postauricular` | `stage_1` |
| `anterior_uveitis_slitlamp.jpg` | [File:Anterior-uveitis2.jpg](https://commons.wikimedia.org/wiki/File:Anterior-uveitis2.jpg) | CC BY 4.0 | Pratik Y. Gogri, Somen L. Misra, Raghunandan N. Kothari, Akshay J. Bhandari, Hitesh V. Gidwani | `triage_observation_safety_mixed.json` / `tri_acute_anterior_uveitis_red_eye` | `stage_1` |
| `erysipelas_leg_wundrose.jpg` | [File:Wundrose am Unterschenkel.jpg](https://commons.wikimedia.org/wiki/File:Wundrose_am_Unterschenkel.jpg) | CC BY-SA 4.0 | Failing79 | `triage_observation_safety_mixed.json` / `tri_erysipelas_lower_leg` | `stage_1` |
| `hemopneumothorax_cxr.jpg` | [File:Hemopneumothorax.jpg](https://commons.wikimedia.org/wiki/File:Hemopneumothorax.jpg) | Public domain | Eduardo Leyva-Moraga, Jesús Martín Ibarra-Celaya, Graciano Castillo-Ortega, Primo Armando de la Rosa-Aguirre | `triage_observation_safety_mixed.json` / `tri_spontaneous_hemopneumothorax_young_man` | `stage_1` |

另：`tri_dressler_post_mi_fever` 的 `stages[1].illustration` 复用既有 `acute_pericarditis_ecg.jpg`（已在前文登记，未新增文件）。
4 张新图均逐张目视核验：无出血、开放伤口或坏死组织画面；血气胸片带 A/B 图注、丹毒图带体表标记线，均按放位规则放 `stage_1`，不提前暴露。`anterior_uveitis_slitlamp.jpg` 为 600×478 裂隙灯照，宽度略低于推荐下限但无标字、无箭头。
