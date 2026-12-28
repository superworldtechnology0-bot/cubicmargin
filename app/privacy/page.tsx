export const metadata = { title: "Privacy" };
export default function Privacy() {
  return (
    <article className="wrap my-16 max-w-2xl space-y-6 leading-7">
      <h1 className="heading">Privacy and storage</h1>
      <p>
        Guest calculations, saved names and photo thumbnails stay in this
        browser. Anyone with access to this browser profile can see them. Delete
        scenarios from Saved scenarios or clear this site’s data to remove them.
        Downloaded CSVs and printed reports remain on your device.
      </p>
      <h2 className="text-xl">Accounts and photos</h2>
      <p>
        Where sync is enabled, Firebase Authentication processes your email and
        password. Firestore stores the scenarios you save while signed in under
        your user ID. Signing in leaves guest data on this device. Sign out to
        see the guest workspace again.
      </p>
      <p>
        Where hosted photos are enabled, attaching a photo to a cloud scenario
        sends a resized version to Cloudinary via our server. Use product photos
        without addresses or personal information. Deleting a cloud scenario
        also requests deletion of its hosted image. Signing out does not delete
        account data.
      </p>
      <h2 className="text-xl">Hosting</h2>
      <p>
        The hosting provider can process request details such as your IP address
        and browser for delivery and security. CubicMargin does not include
        third-party advertising or analytics scripts.
      </p>
    </article>
  );
}
