# OfferLens | Windows quick start

Use the [hosted website](https://offerlens-ai.streamlit.app/) or download the [Android APK](https://github.com/Ganeshmogalapalli/OfferLens-AI/raw/refs/heads/main/android/OfferLens.apk) for Android 10 or newer. The app uses the hosted service and requires an internet connection.

Extract the entire ZIP. Open OfferLens and double-click Start.cmd with Python 3.13 installed. First launch installs packages over the internet. Later checks run locally. Leave the terminal open, press Ctrl+C to stop. If Windows uses py instead of python, use PowerShell in this folder.

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost

The app uses only the JobKavach classifier in india.joblib. It loads silently on first analysis and is cached for later reviews. Only load model files from a trusted source.

## Use on a phone or tablet

Use **Start.cmd** for laptop-only access. For mobile browsers, connect both devices to the same trusted home Wi-Fi and double-click **Start Phone.cmd**. Select the number for the laptop's Wi-Fi IPv4 address (check with ipconfig if several appear). Open **Connect a phone on this Wi-Fi** and scan the QR code or enter the printed address including port 8502. The laptop must stay awake. Press Ctrl+C in the launcher to stop sharing.

Phone mode serves HTTP without authentication or encryption. Others on that network may open the app. Remove sensitive information before uploading. The laptop processes the files. Each browser starts a separate review. This does not publish an internet site.

## Review an offer

Paste text or upload a PNG, JPEG or PDF and click **Extract text**. Files are processed locally. The limits are 10 MB, 20 megapixels per image and 10 PDF pages. RapidOCR reads images and pages with fewer than 30 selectable characters. Check the extracted text before clicking **Analyse offer**. Mixed pages can omit embedded images, and OCR can misread numbers or spacing.

**Warnings** uses phrase rules for advance fees, sensitive information, missing interviews, task scams and software installation. **Offer details** extracts email addresses, web links, Indian mobile numbers, amounts, work arrangements, contract types and job references. These checks do not authenticate employers or verify links. The downloadable text report may contain personal information.

**Why this score?** shows exact linear SHAP values for calibrated log odds relative to an all-zero TF-IDF vector. Each feature contributes its value times the classifier coefficient times the calibration slope. Add the blank-input intercept, displayed terms and remaining terms, then apply the logistic function to recover the score before rounding. This reference represents blank input rather than the average posting.

Run checks with `.\.venv\Scripts\python.exe -m unittest test_review`.

## Retrain the active JobKavach model

After setup, run this in PowerShell inside OfferLens, then restart the app.

    .\.venv\Scripts\python.exe train.py --india

This downloads JobKavach v1 by srujansrutha (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). If downloading fails, get train_raw.jsonl and test.jsonl from https://huggingface.co/datasets/srujansrutha/jobkavach-india-job-scams/tree/main and place both in data. Repeat the command. The saved india.joblib replaces the active classifier. The bundled version uses logistic regression, selected by validation F1.

Only the message text enters the classifier. We omit ambiguous suspicious labels for binary training and evaluation, normalize whitespace and remove duplicate/conflicting keys. The published test split is reserved for evaluation. Read the results by source. The dataset reuses EMSCAD and adds many template-generated messages. Scores on those templates may overstate performance on current Indian offers. Do not compare metrics across datasets as if they came from the same test.

## Historical EMSCAD benchmark (offline only)

Run .\.venv\Scripts\python.exe train.py with the bundled CSV. Source is the Employment Scam Aegean Dataset by Vidros et al. (2017), via Shivam Bansal, CC0, https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction

We combine five text fields, remove normalized duplicates and conflicting labels, then reserve 20% for testing. Of the remaining ads, 70% fit the word and phrase TF-IDF vocabulary and classifiers, 15% fit sigmoid calibration and 15% select by fraud F1. The baseline is a fresh fit of the original balanced logistic method on identical training rows. Results are in results.json. Similar ads may still cross splits.

At 50%, the SVM caught 110 of 142 frauds and wrongly flagged 9 of 3,008 ordinary ads. The baseline caught 118 and wrongly flagged 26. Calibration improved average squared score error but cannot account for new kinds of messages. Phrase bars show TF-IDF times classifier weight times calibration slope. They explain the model's log odds, not recruiter intent.

## Demo

The internship sample paraphrases Amazon listing 10572995. The fictional fee sample triggers three phrase checks. For scores below 50%, the app and download include an overview of the role, duties, eligibility, skills, pay, schedule and application process. English phrase and heading rules group the original text. Missing matches are labelled, and unusual wording can lead to incomplete or misplaced excerpts. A low score does not verify the employer.

## Career assistant

Paste a job description directly in Career match or copy it from Check offer. Paste your skills or import a PDF, JPEG or PNG resume. Check skills lists recognised names found in both texts and skills to review. Open Get ready for the interview to practise with prompts based on those skills. The skill report includes the prompts. Check the listing for preferred skills and alternatives, and read the original graduation date ranges.

Paste both descriptions directly into Compare, or copy Check offer text into Offer A. Compare uses the same fraud model and the resume submitted in Career match. Review reports before sharing.

Offer details compares domains against an independently supplied domain. The optional careers search sends the company name to Google only when opened. No live employer, email ownership or link verification is performed. Selected Hindi and Telugu text patterns are supported. Image recognition is not optimised for these scripts. Predominantly regional text receives no fraud probability.

## Hosting

The included Dockerfile expects a Linux container host with WebSocket support. Build from this directory with docker build -t offerlens . and test locally with docker run --rm -p 127.0.0.1:8501:8501 offerlens. PORT defaults to 8501. Health endpoint: /_stcore/health. Configure HTTPS and access limits before accepting personal documents. Hosted inputs are processed by the host. Do not expose Start Phone.cmd to the internet.

The manifest supports standalone display on compatible browsers. Installation can require HTTPS. The app cannot analyse offers offline. No external hosting is included in the archive.

Run the checks with .\.venv\Scripts\python.exe -m unittest test_review test_career. The training instructions above apply to the full development folder only.
