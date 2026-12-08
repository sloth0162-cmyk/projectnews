
from pipeline.article_check import check_article
from pipeline.article_updater import update_article


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

MAX_REPAIR_ATTEMPTS = 2

REPAIR_ACTIONS = {
    "research_and_rewrite",
    "complete_ending",
}


# --------------------------------------------------
# 2. RESULT HELPER
# --------------------------------------------------

def build_result(
    status,
    summary,
    attempts,
    reason,
    validation_history,
):
    """
    Prepare the final validation result.
    """

    return {
        "status": status,
        "valid": status == "valid",
        "summary": summary,
        "attempts": attempts,
        "reason": reason,
        "validation_history": validation_history,
    }


# --------------------------------------------------
# 3. MAIN VALIDATION COORDINATOR
# --------------------------------------------------

def validate_article(title, summary, source_content):
    """
    Validate and repair a Sloth Newz article.

    Workflow:
        1. Validate the original summary.
        2. Accept if valid.
        3. Reject immediately if action is reject.
        4. Repair if required.
        5. Revalidate the repaired summary.
        6. Allow a maximum of two repair attempts.
        7. Reject if it still fails.

    Returns:
        status:
            valid, rejected or error

        valid:
            True or False

        summary:
            Final summary

        attempts:
            Number of repair attempts

        reason:
            Explanation of the final result

        validation_history:
            Results from every validation check.
    """

    print("\n========================================")
    print("🛡️ ARTICLE QUALITY CONTROL STARTED")
    print("========================================")

    # ----------------------------------------------
    # STEP 1: CHECK INPUT
    # ----------------------------------------------

    if not title or not title.strip():
        raise ValueError("Article title is empty")

    if not summary or not summary.strip():
        raise ValueError("Article summary is empty")

    if not source_content or not source_content.strip():
        raise ValueError("Original source content is empty")

    title = title.strip()
    current_summary = summary.strip()
    source_content = source_content.strip()

    attempts = 0
    validation_history = []

    print(f"📰 Article: {title}")

    # ----------------------------------------------
    # STEP 2: INITIAL VALIDATION
    # ----------------------------------------------

    try:

        print("\n🔍 Initial article validation...")

        validation_result = check_article(
            title,
            current_summary,
            source_content,
        )

    except Exception as error:

        print(f"❌ Initial validation failed: {error}")

        return build_result(
            status="error",
            summary=current_summary,
            attempts=attempts,
            reason=f"Initial validation error: {error}",
            validation_history=validation_history,
        )

    validation_history.append({
        "check": 0,
        "result": validation_result,
    })

    action = validation_result["action"]

    # ----------------------------------------------
    # STEP 3: CHECK INITIAL RESULT
    # ----------------------------------------------

    if validation_result["valid"] and action == "valid":

        print("\n✅ Article passed validation")

        return build_result(
            status="valid",
            summary=current_summary,
            attempts=attempts,
            reason=validation_result["reason"],
            validation_history=validation_history,
        )

    if validation_result["valid"] != (action == "valid"):

        return build_result(
            status="error",
            summary=current_summary,
            attempts=attempts,
            reason="Inconsistent validation response: "
                   "valid and action fields do not agree.",
            validation_history=validation_history,
        )

    if action == "reject":

        print("\n❌ Article rejected by validator")

        return build_result(
            status="rejected",
            summary=current_summary,
            attempts=attempts,
            reason=validation_result["reason"],
            validation_history=validation_history,
        )

    if action not in REPAIR_ACTIONS:

        return build_result(
            status="error",
            summary=current_summary,
            attempts=attempts,
            reason=f"Unsupported validation action: {action}",
            validation_history=validation_history,
        )

    # ----------------------------------------------
    # STEP 4: REPAIR AND REVALIDATE
    # ----------------------------------------------

    while attempts < MAX_REPAIR_ATTEMPTS:

        attempts += 1

        print("\n========================================")
        print(f"🛠️ REPAIR ATTEMPT {attempts}/{MAX_REPAIR_ATTEMPTS}")
        print("========================================")

        # ------------------------------------------
        # REPAIR ARTICLE
        # ------------------------------------------

        try:

            updated_summary = update_article(
                title=title,
                summary=current_summary,
                source_content=source_content,
                validation_result=validation_result,
            )

            if not updated_summary or not updated_summary.strip():

                raise ValueError(
                    "Article updater returned an empty summary"
                )

            current_summary = updated_summary.strip()

            print("✅ Article repair completed")

        except Exception as error:

            print(f"❌ Article repair failed: {error}")

            return build_result(
                status="error",
                summary=current_summary,
                attempts=attempts,
                reason=f"Article repair failed: {error}",
                validation_history=validation_history,
            )

        # ------------------------------------------
        # REVALIDATE REPAIRED SUMMARY
        # ------------------------------------------

        try:

            print("\n🔍 Revalidating repaired article...")

            validation_result = check_article(
                title,
                current_summary,
                source_content,
            )

        except Exception as error:

            print(f"❌ Revalidation failed: {error}")

            return build_result(
                status="error",
                summary=current_summary,
                attempts=attempts,
                reason=f"Revalidation error: {error}",
                validation_history=validation_history,
            )

        validation_history.append({
            "check": attempts,
            "result": validation_result,
        })

        action = validation_result["action"]

        # ------------------------------------------
        # ACCEPT IF VALID
        # ------------------------------------------

        if validation_result["valid"] and action == "valid":

            print("\n========================================")
            print("✅ ARTICLE PASSED QUALITY CONTROL")
            print("========================================")

            return build_result(
                status="valid",
                summary=current_summary,
                attempts=attempts,
                reason=validation_result["reason"],
                validation_history=validation_history,
            )

        # ------------------------------------------
        # CHECK RESPONSE CONSISTENCY
        # ------------------------------------------

        if validation_result["valid"] != (action == "valid"):

            return build_result(
                status="error",
                summary=current_summary,
                attempts=attempts,
                reason="Inconsistent validation response: "
                       "valid and action fields do not agree.",
                validation_history=validation_history,
            )

        # ------------------------------------------
        # REJECT IMMEDIATELY IF REQUIRED
        # ------------------------------------------

        if action == "reject":

            print("\n❌ Article rejected by validator")

            return build_result(
                status="rejected",
                summary=current_summary,
                attempts=attempts,
                reason=validation_result["reason"],
                validation_history=validation_history,
            )

        if action not in REPAIR_ACTIONS:

            return build_result(
                status="error",
                summary=current_summary,
                attempts=attempts,
                reason=f"Unsupported validation action: {action}",
                validation_history=validation_history,
            )

        print(f"⚠️ Article still has issues: {validation_result['issues']}")

    # ----------------------------------------------
    # STEP 5: MAXIMUM REPAIR ATTEMPTS REACHED
    # ----------------------------------------------

    print("\n========================================")
    print("❌ ARTICLE FAILED QUALITY CONTROL")
    print("========================================")

    final_reason = (
        f"Article remained invalid after "
        f"{MAX_REPAIR_ATTEMPTS} repair attempts. "
        f"Last issue: {validation_result['reason']}"
    )

    return build_result(
        status="rejected",
        summary=current_summary,
        attempts=attempts,
        reason=final_reason,
        validation_history=validation_history,
    )


# --------------------------------------------------
# 4. MODULE READY
# --------------------------------------------------

print("✅ Article validation coordinator loaded")
